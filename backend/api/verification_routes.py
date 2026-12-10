"""Private ownership verification routes (never leaks expected_answer_private)."""
from fastapi import APIRouter, Depends, HTTPException, status

from backend.agents.notification_agent import create_notification, notify_admins
from backend.agents.ownership_agent import ensure_verification_questions, evaluate_verification_submission
from backend.models.database import db_session, parse_json_field
from backend.models.schemas import VerificationSubmitRequest
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/api/verification", tags=["verification"])


@router.get("/{match_id}/questions")
def get_verification_questions(match_id: str, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        m = conn.execute("SELECT id FROM ai_matches WHERE id = ?", (match_id,)).fetchone()
        if not m:
            raise HTTPException(status_code=404, detail="Match not found")

        attempts_used = conn.execute(
            "SELECT COUNT(*) FROM verification_responses WHERE match_id = ? AND claimant_user_id = ?",
            (match_id, user["id"]),
        ).fetchone()[0]

    questions = ensure_verification_questions(match_id)
    # Only public fields: id, match_id, question_order, question_text, question_type
    return {
        "match_id": match_id,
        "attempts_used": attempts_used,
        "max_attempts": 3,
        "questions": questions,
    }


@router.post("/{match_id}/submit")
def submit_verification_answers(match_id: str, payload: VerificationSubmitRequest, user: dict = Depends(get_current_user)):
    try:
        result = evaluate_verification_submission(
            match_id=match_id,
            claimant_user_id=user["id"],
            submitted_answers=[a.model_dump() for a in payload.answers],
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc

    create_notification(
        user_id=user["id"],
        notif_type="verification_completed",
        title="Ownership Verification Submitted",
        message=(
            f"Attempt #{result['attempt_number']} evaluated (AI score: {result['ai_evaluation_score']}%). "
            "Submitted for authorised staff/administrator confirmation."
        ),
        related_entity_type="recovery_request",
        related_entity_id=result["recovery_request_id"],
    )
    notify_admins(
        title="New Ownership Verification Pending Review",
        message=f"Claimant {user['full_name']} submitted verification for match {match_id[:8]} (Status: {result['status']}).",
        entity_type="verification_response",
        entity_id=result["response_id"],
    )
    return result


@router.get("/{match_id}/history")
def get_verification_history(match_id: str, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        if user["role"] in ("admin", "staff"):
            rows = conn.execute(
                "SELECT * FROM verification_responses WHERE match_id = ? ORDER BY attempt_number DESC",
                (match_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM verification_responses WHERE match_id = ? AND claimant_user_id = ? ORDER BY attempt_number DESC",
                (match_id, user["id"]),
            ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        d["answers"] = parse_json_field(d.pop("answers_json", "[]"), [])
        d["consistency_flags"] = parse_json_field(d.get("consistency_flags"), [])
        d["requires_admin_review"] = bool(d.get("requires_admin_review"))
        items.append(d)
    return {"history": items}
