"""Recovery request management, appointment scheduling, and item handover confirmation."""
import secrets
from fastapi import APIRouter, Depends, HTTPException

from backend.agents.notification_agent import create_notification
from backend.agents.state import log_agent_execution
from backend.models.database import db_session, new_uuid, now_iso
from backend.models.schemas import RecoveryScheduleRequest
from backend.services.auth_service import get_current_user, require_roles

router = APIRouter(prefix="/api/recovery", tags=["recovery"])


@router.get("")
def list_recovery_requests(user: dict = Depends(get_current_user)):
    with db_session() as conn:
        if user["role"] in ("admin", "staff"):
            rows = conn.execute(
                """
                SELECT rr.*, p.full_name AS claimant_name, li.item_name AS lost_item_name,
                       li.report_code AS lost_code, fi.item_name AS found_item_name,
                       fi.report_code AS found_code, fi.handover_location
                FROM recovery_requests rr
                JOIN profiles p ON p.id = rr.claimant_user_id
                JOIN lost_items li ON li.id = rr.lost_item_id
                JOIN found_items fi ON fi.id = rr.found_item_id
                ORDER BY rr.updated_at DESC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT rr.*, p.full_name AS claimant_name, li.item_name AS lost_item_name,
                       li.report_code AS lost_code, fi.item_name AS found_item_name,
                       fi.report_code AS found_code, fi.handover_location
                FROM recovery_requests rr
                JOIN profiles p ON p.id = rr.claimant_user_id
                JOIN lost_items li ON li.id = rr.lost_item_id
                JOIN found_items fi ON fi.id = rr.found_item_id
                WHERE rr.claimant_user_id = ?
                ORDER BY rr.updated_at DESC
                """,
                (user["id"],),
            ).fetchall()

        results = []
        for r in rows:
            d = dict(r)
            appts = [
                dict(a)
                for a in conn.execute(
                    "SELECT * FROM recovery_appointments WHERE recovery_request_id = ? ORDER BY created_at DESC",
                    (d["id"],),
                ).fetchall()
            ]
            d["appointments"] = appts
            results.append(d)
    return {"recovery_requests": results}


@router.post("/{recovery_id}/schedule")
def schedule_collection_appointment(
    recovery_id: str, payload: RecoveryScheduleRequest, user: dict = Depends(get_current_user)
):
    with db_session() as conn:
        rr = conn.execute("SELECT * FROM recovery_requests WHERE id = ?", (recovery_id,)).fetchone()
        if not rr:
            raise HTTPException(status_code=404, detail="Recovery request not found")
        if user["role"] not in ("admin", "staff") and rr["claimant_user_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="Not authorised")
        if rr["status"] not in ("Ownership Verified", "Collection Scheduled"):
            raise HTTPException(
                status_code=400,
                detail="Ownership must be verified by staff/admin before scheduling a collection appointment.",
            )

        appt_id = new_uuid()
        now = now_iso()
        handover_code = f"NBU-{secrets.randbelow(9000) + 1000}"
        conn.execute(
            """
            INSERT INTO recovery_appointments (
              id, recovery_request_id, scheduled_date, scheduled_time_slot, collection_location,
              coordinator_id, handover_code, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?)
            """,
            (
                appt_id,
                recovery_id,
                payload.scheduled_date,
                payload.scheduled_time_slot,
                payload.collection_location,
                user["id"] if user["role"] in ("admin", "staff") else None,
                handover_code,
                now,
                now,
            ),
        )
        conn.execute(
            "UPDATE recovery_requests SET status = 'Collection Scheduled', notes = COALESCE(?, notes), updated_at = ? WHERE id = ?",
            (payload.notes, now, recovery_id),
        )

    create_notification(
        user_id=rr["claimant_user_id"],
        notif_type="recovery_appointment_scheduled",
        title="Collection Appointment Scheduled",
        message=f"Scheduled for {payload.scheduled_date} ({payload.scheduled_time_slot}) at {payload.collection_location}. Handover code: {handover_code}.",
        related_entity_type="recovery_request",
        related_entity_id=recovery_id,
    )
    log_agent_execution(
        workflow_run_id=new_uuid(),
        agent_name="notification_recovery_agent",
        action="schedule_collection_appointment",
        input_summary={"recovery_id": recovery_id, "date": payload.scheduled_date},
        output_summary={"handover_code": handover_code, "location": payload.collection_location},
        duration_ms=5,
    )
    return {"appointment_id": appt_id, "handover_code": handover_code, "status": "Collection Scheduled"}


@router.post("/{recovery_id}/confirm-handover")
def confirm_item_handover(
    recovery_id: str, user: dict = Depends(require_roles("admin", "staff"))
):
    now = now_iso()
    with db_session() as conn:
        rr = conn.execute("SELECT * FROM recovery_requests WHERE id = ?", (recovery_id,)).fetchone()
        if not rr:
            raise HTTPException(status_code=404, detail="Recovery request not found")

        conn.execute(
            "UPDATE recovery_requests SET status = 'Recovered', recovered_at = ?, reviewed_by = ?, updated_at = ? WHERE id = ?",
            (now, user["id"], now, recovery_id),
        )
        conn.execute(
            "UPDATE recovery_appointments SET status = 'completed', handover_confirmed_by = ?, handover_confirmed_at = ?, updated_at = ? WHERE recovery_request_id = ?",
            (user["id"], now, now, recovery_id),
        )
        conn.execute("UPDATE lost_items SET status = 'recovered', updated_at = ? WHERE id = ?", (now, rr["lost_item_id"]))
        conn.execute(
            "UPDATE found_items SET status = 'recovered', current_item_status = 'returned', updated_at = ? WHERE id = ?",
            (now, rr["found_item_id"]),
        )
        conn.execute("UPDATE ai_matches SET status = 'verified', updated_at = ? WHERE id = ?", (now, rr["match_id"]))

    create_notification(
        user_id=rr["claimant_user_id"],
        notif_type="item_recovered",
        title="Item Recovered & Handover Confirmed",
        message="Your item handover has been confirmed by campus staff and recorded in the recovery archive.",
        related_entity_type="recovery_request",
        related_entity_id=recovery_id,
    )
    return {"status": "Recovered", "recovered_at": now}
