"""AI Match inspection and manual coordinator re-run routes."""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend.models.database import db_session, parse_json_field
from backend.models.schemas import sanitize_item_public
from backend.services.auth_service import get_current_user
from backend.workflows.coordinator import run_matching_coordinator

router = APIRouter(prefix="/api/matches", tags=["matches"])


def _hydrate_match(conn, row: dict[str, Any], viewer_id: str, viewer_role: str) -> dict[str, Any]:
    lost = dict(conn.execute("SELECT * FROM lost_items WHERE id = ?", (row["lost_item_id"],)).fetchone())
    found = dict(conn.execute("SELECT * FROM found_items WHERE id = ?", (row["found_item_id"],)).fetchone())
    lost_imgs = conn.execute("SELECT public_url FROM item_images WHERE item_type = 'lost' AND lost_item_id = ? LIMIT 1", (lost["id"],)).fetchone()
    found_imgs = conn.execute("SELECT public_url FROM item_images WHERE item_type = 'found' AND found_item_id = ? LIMIT 1", (found["id"],)).fetchone()
    lost["primary_image_url"] = lost_imgs["public_url"] if lost_imgs else None
    found["primary_image_url"] = found_imgs["public_url"] if found_imgs else None

    rec = conn.execute(
        "SELECT id, status, verification_attempts FROM recovery_requests WHERE match_id = ? ORDER BY created_at DESC LIMIT 1",
        (row["id"],),
    ).fetchone()

    return {
        "id": row["id"],
        "overall_score": row["overall_score"],
        "confidence_band": row["confidence_band"],
        "image_similarity_score": row["image_similarity_score"],
        "description_similarity_score": row["description_similarity_score"],
        "category_compatibility_score": row["category_compatibility_score"],
        "location_proximity_score": row["location_proximity_score"],
        "time_compatibility_score": row["time_compatibility_score"],
        "matching_characteristics": parse_json_field(row["matching_characteristics"], []),
        "reasoning_summary": row["reasoning_summary"],
        "weights_used": parse_json_field(row["weights_used"], {}),
        "execution_mode": row["execution_mode"],
        "status": row["status"],
        "is_demo": bool(row["is_demo"]),
        "created_at": row["created_at"],
        "lost_item": sanitize_item_public(lost, viewer_id, viewer_role),
        "found_item": sanitize_item_public(found, viewer_id, viewer_role),
        "recovery_request": dict(rec) if rec else None,
    }


@router.get("")
def list_matches(user: dict = Depends(get_current_user)):
    with db_session() as conn:
        if user["role"] in ("admin", "staff"):
            rows = conn.execute("SELECT * FROM ai_matches ORDER BY overall_score DESC, created_at DESC").fetchall()
        else:
            rows = conn.execute(
                """
                SELECT m.* FROM ai_matches m
                JOIN lost_items li ON li.id = m.lost_item_id
                JOIN found_items fi ON fi.id = m.found_item_id
                WHERE li.user_id = ? OR fi.user_id = ? OR li.is_demo = 1
                ORDER BY m.overall_score DESC, m.created_at DESC
                """,
                (user["id"], user["id"]),
            ).fetchall()
        matches = [_hydrate_match(conn, dict(r), user["id"], user["role"]) for r in rows]
    return {"matches": matches}


@router.get("/{match_id}")
def get_match(match_id: str, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM ai_matches WHERE id = ?", (match_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Match not found")
        return _hydrate_match(conn, dict(row), user["id"], user["role"])


@router.post("/run/{item_type}/{item_id}")
def trigger_matching(item_type: str, item_id: str, user: dict = Depends(get_current_user)):
    if item_type not in ("lost", "found"):
        raise HTTPException(status_code=400, detail="item_type must be 'lost' or 'found'")
    return run_matching_coordinator(item_type, item_id)
