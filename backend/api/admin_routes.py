"""Administration, staff verification review, agent logs, analytics & CSV export routes."""
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from backend.agents.notification_agent import create_notification
from backend.config import settings
from backend.models.database import db_session, new_uuid, now_iso, parse_json_field
from backend.models.schemas import AdminDecisionRequest, MatchingWeightsUpdate
from backend.services.analytics_service import compute_analytics, export_analytics_csv
from backend.services.auth_service import require_roles
from backend.services.seed_service import seed_demo_data_if_empty

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview")
def admin_overview(user: dict = Depends(require_roles("admin", "staff"))):
    with db_session() as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
        lost_reports = conn.execute("SELECT COUNT(*) FROM lost_items WHERE status != 'removed'").fetchone()[0]
        found_reports = conn.execute("SELECT COUNT(*) FROM found_items WHERE status != 'removed'").fetchone()[0]
        ai_matches = conn.execute("SELECT COUNT(*) FROM ai_matches").fetchone()[0]
        pending_verifs = conn.execute(
            "SELECT COUNT(*) FROM verification_responses WHERE status IN ('pending_review', 'ai_passed_awaiting_admin', 'flagged')"
        ).fetchone()[0]
        recovered_items = conn.execute("SELECT COUNT(*) FROM recovery_requests WHERE status = 'Recovered'").fetchone()[0]
        disputes = conn.execute("SELECT COUNT(*) FROM verification_responses WHERE status = 'flagged'").fetchone()[0]

    return {
        "total_users": total_users,
        "lost_reports": lost_reports,
        "found_reports": found_reports,
        "ai_matches": ai_matches,
        "pending_verifications": pending_verifs,
        "recovered_items": recovered_items,
        "unresolved_disputes": disputes,
        "execution_mode": settings.execution_mode,
        "weights": settings.MATCH_WEIGHTS,
    }


@router.get("/users")
def list_users(user: dict = Depends(require_roles("admin", "staff"))):
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, full_name, email, role, department, student_or_staff_id_masked, is_suspended, created_at FROM profiles ORDER BY created_at DESC"
        ).fetchall()
    items = []
    for r in rows:
        d = dict(r)
        d["is_suspended"] = bool(d["is_suspended"])
        items.append(d)
    return {"users": items}


@router.post("/users/{target_user_id}/role")
def update_user_role(target_user_id: str, role: str = Query(...), user: dict = Depends(require_roles("admin"))):
    if role not in ("user", "staff", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role")
    with db_session() as conn:
        conn.execute("UPDATE profiles SET role = ?, updated_at = ? WHERE id = ?", (role, now_iso(), target_user_id))
    return {"status": "updated", "role": role}


@router.post("/users/{target_user_id}/suspend")
def toggle_suspend_user(target_user_id: str, suspend: bool = Query(...), user: dict = Depends(require_roles("admin"))):
    if target_user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot suspend your own account")
    with db_session() as conn:
        conn.execute(
            "UPDATE profiles SET is_suspended = ?, updated_at = ? WHERE id = ?",
            (1 if suspend else 0, now_iso(), target_user_id),
        )
    return {"status": "suspended" if suspend else "active"}


@router.get("/verifications")
def list_verifications_for_review(user: dict = Depends(require_roles("admin", "staff"))):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT vr.*, p.full_name AS claimant_name, p.email AS claimant_email,
                   m.overall_score, m.lost_item_id, m.found_item_id,
                   li.item_name AS lost_item_name, fi.item_name AS found_item_name,
                   fi.private_identifying_details AS found_private_details
            FROM verification_responses vr
            JOIN profiles p ON p.id = vr.claimant_user_id
            JOIN ai_matches m ON m.id = vr.match_id
            JOIN lost_items li ON li.id = m.lost_item_id
            JOIN found_items fi ON fi.id = m.found_item_id
            ORDER BY vr.created_at DESC
            """
        ).fetchall()

        results = []
        for r in rows:
            d = dict(r)
            d["answers"] = parse_json_field(d.pop("answers_json", "[]"), [])
            d["consistency_flags"] = parse_json_field(d.get("consistency_flags"), [])
            d["requires_admin_review"] = bool(d.get("requires_admin_review"))
            qs = conn.execute(
                "SELECT id, question_order, question_text, expected_answer_private FROM verification_questions WHERE match_id = ? ORDER BY question_order",
                (d["match_id"],),
            ).fetchall()
            d["questions_with_expected"] = [dict(q) for q in qs]
            results.append(d)
    return {"verifications": results}


@router.post("/verifications/{response_id}/decision")
def decide_verification(
    response_id: str, payload: AdminDecisionRequest, user: dict = Depends(require_roles("admin", "staff"))
):
    now = now_iso()
    with db_session() as conn:
        vr = conn.execute("SELECT * FROM verification_responses WHERE id = ?", (response_id,)).fetchone()
        if not vr:
            raise HTTPException(status_code=404, detail="Verification response not found")

        new_vr_status = "approved" if payload.decision == "approved" else ("rejected" if payload.decision == "rejected" else "flagged")
        conn.execute(
            "UPDATE verification_responses SET status = ?, updated_at = ? WHERE id = ?",
            (new_vr_status, now, response_id),
        )

        rec_status = "Ownership Verified" if payload.decision == "approved" else ("Rejected" if payload.decision == "rejected" else "Under Review")
        conn.execute(
            "UPDATE recovery_requests SET status = ?, reviewed_by = ?, notes = ?, updated_at = ? WHERE match_id = ? AND claimant_user_id = ?",
            (rec_status, user["id"], payload.reason, now, vr["match_id"], vr["claimant_user_id"]),
        )
        conn.execute(
            "INSERT INTO admin_reviews (id, entity_type, entity_id, reviewer_id, decision, reason, created_at, updated_at) VALUES (?, 'verification_response', ?, ?, ?, ?, ?, ?)",
            (new_uuid(), response_id, user["id"], payload.decision, payload.reason, now, now),
        )

    create_notification(
        user_id=vr["claimant_user_id"],
        notif_type="recovery_request_approved" if payload.decision == "approved" else "new_admin_message",
        title=f"Ownership Verification {payload.decision.title()}",
        message=f"Staff review decision: {payload.decision}. Note: {payload.reason}",
        related_entity_type="ai_match",
        related_entity_id=vr["match_id"],
    )
    return {"status": new_vr_status, "recovery_status": rec_status}


@router.post("/items/{item_type}/{item_id}/remove")
def remove_inappropriate_item(
    item_type: str, item_id: str, payload: AdminDecisionRequest, user: dict = Depends(require_roles("admin", "staff"))
):
    if item_type not in ("lost", "found"):
        raise HTTPException(status_code=400, detail="Invalid item_type")
    tbl = "lost_items" if item_type == "lost" else "found_items"
    now = now_iso()
    with db_session() as conn:
        cur = conn.execute(f"UPDATE {tbl} SET status = 'removed', updated_at = ? WHERE id = ?", (now, item_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
        conn.execute(
            "INSERT INTO admin_reviews (id, entity_type, entity_id, reviewer_id, decision, reason, created_at, updated_at) VALUES (?, ?, ?, ?, 'removed', ?, ?, ?)",
            (new_uuid(), f"{item_type}_item", item_id, user["id"], payload.reason, now, now),
        )
    return {"status": "removed"}


@router.get("/agent-logs")
def get_agent_logs(limit: int = Query(default=60, le=200), user: dict = Depends(require_roles("admin", "staff"))):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM agent_logs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    logs = []
    for r in rows:
        d = dict(r)
        d["input_summary"] = parse_json_field(d.get("input_summary"), {})
        d["output_summary"] = parse_json_field(d.get("output_summary"), {})
        logs.append(d)
    return {"logs": logs}


@router.put("/weights")
def update_matching_weights(payload: MatchingWeightsUpdate, user: dict = Depends(require_roles("admin"))):
    total = round(payload.image + payload.description + payload.category + payload.location + payload.time, 2)
    if abs(total - 1.0) > 0.05:
        raise HTTPException(status_code=400, detail=f"Weights must sum to ~1.0 (got {total})")
    settings.MATCH_WEIGHTS.update(payload.model_dump())
    return {"weights": settings.MATCH_WEIGHTS}


@router.get("/analytics")
def get_analytics(
    category: Optional[str] = Query(default="all"),
    location: Optional[str] = Query(default="all"),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    user: dict = Depends(require_roles("admin", "staff")),
):
    return compute_analytics(category=category, location=location, date_from=date_from, date_to=date_to)


@router.get("/analytics/export")
def download_analytics_csv(user: dict = Depends(require_roles("admin", "staff"))):
    csv_content = export_analytics_csv()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=findit-analytics-report.csv"},
    )


@router.post("/reset-demo")
def reset_demo_environment(user: dict = Depends(require_roles("admin"))):
    result = seed_demo_data_if_empty(force_reset=True)
    return {"status": "reset_complete", **result}
