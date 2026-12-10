"""Agent 6: Notification and Recovery Agent.
Creates persistent notifications, streams real-time SSE alerts, and coordinates recovery status & admin escalations.
"""
import asyncio
import json
from typing import Any, Optional

from backend.agents.state import MatchingWorkflowState, log_agent_execution, timed_step
from backend.models.database import db_session, new_uuid, now_iso

# In-memory subscriber queues for real-time SSE push per user_id
_USER_STREAMS: dict[str, list[asyncio.Queue[str]]] = {}


def register_stream(user_id: str) -> asyncio.Queue[str]:
    q: asyncio.Queue[str] = asyncio.Queue(maxsize=50)
    _USER_STREAMS.setdefault(user_id, []).append(q)
    return q


def unregister_stream(user_id: str, q: asyncio.Queue[str]) -> None:
    queues = _USER_STREAMS.get(user_id, [])
    if q in queues:
        queues.remove(q)


def create_notification(
    user_id: str,
    notif_type: str,
    title: str,
    message: str,
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[str] = None,
) -> dict[str, Any]:
    notif_id = new_uuid()
    now = now_iso()
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO notifications (
              id, user_id, type, title, message, related_entity_type, related_entity_id,
              is_read, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (notif_id, user_id, notif_type, title, message, related_entity_type, related_entity_id, now, now),
        )

    payload = {
        "id": notif_id,
        "user_id": user_id,
        "type": notif_type,
        "title": title,
        "message": message,
        "related_entity_type": related_entity_type,
        "related_entity_id": related_entity_id,
        "is_read": False,
        "created_at": now,
    }
    encoded = json.dumps(payload)
    for q in _USER_STREAMS.get(user_id, []):
        try:
            q.put_nowait(encoded)
        except asyncio.QueueFull:
            pass
    return payload


def notify_admins(title: str, message: str, entity_type: str, entity_id: str) -> int:
    with db_session() as conn:
        admins = conn.execute("SELECT id FROM profiles WHERE role IN ('admin', 'staff') AND is_suspended = 0").fetchall()
    count = 0
    for adm in admins:
        create_notification(
            user_id=adm["id"],
            notif_type="new_admin_message",
            title=title,
            message=message,
            related_entity_type=entity_type,
            related_entity_id=entity_id,
        )
        count += 1
    return count


def run_notification_dispatch_node(state: MatchingWorkflowState) -> MatchingWorkflowState:
    t0 = timed_step()
    sent_count = 0
    source_item = state["source_item"]

    with db_session() as conn:
        for match in state.get("persisted_matches", []):
            score = match["overall_score"]
            if score < 50.0:
                continue

            lost_row = conn.execute("SELECT user_id, item_name FROM lost_items WHERE id = ?", (match["lost_item_id"],)).fetchone()
            found_row = conn.execute("SELECT user_id, item_name FROM found_items WHERE id = ?", (match["found_item_id"],)).fetchone()
            if not lost_row or not found_row:
                continue

            is_strong = score >= 75.0
            notif_type = "strong_match_identified" if is_strong else "new_potential_match"
            band_label = "Strong potential match" if is_strong else "Possible match"

            # Notify the person who lost the item
            create_notification(
                user_id=lost_row["user_id"],
                notif_type=notif_type,
                title=f"{band_label} ({score}%) for {lost_row['item_name']}",
                message=(
                    f"FindIt AI identified '{found_row['item_name']}' as a {band_label.lower()} ({score}%). "
                    "Review comparison details and complete private ownership verification to claim."
                ),
                related_entity_type="ai_match",
                related_entity_id=match["id"],
            )
            sent_count += 1

    duration_ms = int((timed_step() - t0) * 1000)
    log_agent_execution(
        workflow_run_id=state["workflow_run_id"],
        agent_name="notification_recovery_agent",
        action="dispatch_match_notifications",
        input_summary={"source_item_id": source_item["id"], "matches_count": len(state.get("persisted_matches", []))},
        output_summary={"notifications_dispatched": sent_count},
        duration_ms=duration_ms,
    )
    return {**state, "notifications_sent": sent_count}
