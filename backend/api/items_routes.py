"""Lost & Found item reporting, browsing, duplicate detection, and dashboard stats."""
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.models.database import db_session, new_uuid, now_iso, parse_json_field
from backend.models.schemas import (
    ITEM_CATEGORIES,
    FoundItemCreateRequest,
    LostItemCreateRequest,
    sanitize_item_public,
)
from backend.services.auth_service import get_current_user, get_optional_user
from backend.services.storage_service import save_base64_image
from backend.workflows.coordinator import run_matching_coordinator

router = APIRouter(prefix="/api/items", tags=["items"])


def _attach_images(conn, items: list[dict[str, Any]], item_type: str) -> list[dict[str, Any]]:
    col = "lost_item_id" if item_type == "lost" else "found_item_id"
    for item in items:
        imgs = conn.execute(
            f"SELECT id, public_url, mime_type, ai_visual_tags, ai_dominant_colors, ai_detected_brand, ai_summary, is_sensitive FROM item_images WHERE item_type = ? AND {col} = ?",
            (item_type, item["id"]),
        ).fetchall()
        formatted_imgs = []
        for img in imgs:
            d = dict(img)
            d["ai_visual_tags"] = parse_json_field(d.get("ai_visual_tags"), [])
            d["ai_dominant_colors"] = parse_json_field(d.get("ai_dominant_colors"), [])
            d["is_sensitive"] = bool(d.get("is_sensitive"))
            formatted_imgs.append(d)
        item["images"] = formatted_imgs
        item["primary_image_url"] = formatted_imgs[0]["public_url"] if formatted_imgs else None
        item["report_type"] = item_type
    return items


@router.get("/categories")
def get_categories():
    return {"categories": ITEM_CATEGORIES}


@router.get("/dashboard-stats")
def get_dashboard_stats(user: dict = Depends(get_current_user)):
    uid = user["id"]
    with db_session() as conn:
        lost_count = conn.execute("SELECT COUNT(*) FROM lost_items WHERE user_id = ? AND status != 'removed'", (uid,)).fetchone()[0]
        found_count = conn.execute("SELECT COUNT(*) FROM found_items WHERE user_id = ? AND status != 'removed'", (uid,)).fetchone()[0]
        all_lost_count = conn.execute("SELECT COUNT(*) FROM lost_items WHERE status != 'removed'").fetchone()[0]
        all_found_count = conn.execute("SELECT COUNT(*) FROM found_items WHERE status != 'removed'").fetchone()[0]

        matches_count = conn.execute(
            """
            SELECT COUNT(*) FROM ai_matches m
            JOIN lost_items li ON li.id = m.lost_item_id
            JOIN found_items fi ON fi.id = m.found_item_id
            WHERE m.overall_score >= 50 AND (li.user_id = ? OR fi.user_id = ?)
            """,
            (uid, uid),
        ).fetchone()[0]

        pending_verif = conn.execute(
            """
            SELECT COUNT(*) FROM recovery_requests
            WHERE claimant_user_id = ? AND status IN ('Match Found', 'Verification Pending', 'Under Review')
            """,
            (uid,),
        ).fetchone()[0]

        recovered_count = conn.execute(
            "SELECT COUNT(*) FROM recovery_requests WHERE claimant_user_id = ? AND status = 'Recovered'",
            (uid,),
        ).fetchone()[0]

        recent_lost = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM lost_items WHERE status != 'removed' ORDER BY created_at DESC LIMIT 4"
            ).fetchall()
        ]
        recent_found = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM found_items WHERE status != 'removed' ORDER BY created_at DESC LIMIT 4"
            ).fetchall()
        ]
        _attach_images(conn, recent_lost, "lost")
        _attach_images(conn, recent_found, "found")

        recent_notifications = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 5",
                (uid,),
            ).fetchall()
        ]
        for n in recent_notifications:
            n["is_read"] = bool(n["is_read"])

        recent_recoveries = [
            dict(r)
            for r in conn.execute(
                """
                SELECT rr.*, li.item_name AS lost_item_name, fi.item_name AS found_item_name
                FROM recovery_requests rr
                JOIN lost_items li ON li.id = rr.lost_item_id
                JOIN found_items fi ON fi.id = rr.found_item_id
                WHERE rr.claimant_user_id = ?
                ORDER BY rr.updated_at DESC LIMIT 5
                """,
                (uid,),
            ).fetchall()
        ]

    return {
        "stats": {
            "my_lost_items": lost_count,
            "my_found_items": found_count,
            "platform_lost_items": all_lost_count,
            "platform_found_items": all_found_count,
            "potential_matches": matches_count,
            "pending_verifications": pending_verif,
            "recovered_items": recovered_count,
        },
        "recent_lost": [sanitize_item_public(i, uid, user["role"]) for i in recent_lost],
        "recent_found": [sanitize_item_public(i, uid, user["role"]) for i in recent_found],
        "recent_notifications": recent_notifications,
        "recent_recoveries": recent_recoveries,
    }


@router.post("/lost", status_code=status.HTTP_201_CREATED)
def create_lost_item(payload: LostItemCreateRequest, user: dict = Depends(get_current_user)):
    if payload.category not in ITEM_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category")

    with db_session() as conn:
        if not payload.allow_duplicate:
            dup = conn.execute(
                """
                SELECT id, report_code FROM lost_items
                WHERE user_id = ? AND lower(item_name) = lower(?) AND category = ? AND lost_date = ? AND status != 'removed'
                """,
                (user["id"], payload.item_name.strip(), payload.category, payload.lost_date),
            ).fetchone()
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Possible duplicate of existing report {dup['report_code']}. Set allow_duplicate=true to submit anyway.",
                )

        item_id = new_uuid()
        report_code = f"FND-L-{new_uuid()[:6].upper()}"
        now = now_iso()

        conn.execute(
            """
            INSERT INTO lost_items (
              id, report_code, user_id, institution_id, item_name, category, description,
              lost_date, approximate_time, lost_location, institution_or_event,
              colour, brand, distinguishing_features, private_identifying_details,
              additional_details, contact_preference, status, is_demo, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', 0, ?, ?)
            """,
            (
                item_id,
                report_code,
                user["id"],
                user.get("institution_id"),
                payload.item_name.strip(),
                payload.category,
                payload.description.strip(),
                payload.lost_date,
                payload.approximate_time,
                payload.lost_location.strip(),
                payload.institution_or_event.strip(),
                payload.colour,
                payload.brand,
                payload.distinguishing_features,
                payload.private_identifying_details,
                payload.additional_details,
                payload.contact_preference,
                now,
                now,
            ),
        )

        if payload.image_base64:
            saved = save_base64_image(payload.image_base64, payload.image_mime_type, payload.image_filename)
            conn.execute(
                """
                INSERT INTO item_images (
                  id, item_type, lost_item_id, storage_path, public_url, mime_type,
                  file_size_bytes, is_sensitive, created_at, updated_at
                ) VALUES (?, 'lost', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_uuid(),
                    item_id,
                    saved["storage_path"],
                    saved["public_url"],
                    saved["mime_type"],
                    saved["file_size_bytes"],
                    1 if payload.category == "Identification cards" else 0,
                    now,
                    now,
                ),
            )

    ai_result = run_matching_coordinator("lost", item_id)
    with db_session() as conn:
        row = dict(conn.execute("SELECT * FROM lost_items WHERE id = ?", (item_id,)).fetchone())
        _attach_images(conn, [row], "lost")

    return {"item": row, "ai_workflow": ai_result}


@router.post("/found", status_code=status.HTTP_201_CREATED)
def create_found_item(payload: FoundItemCreateRequest, user: dict = Depends(get_current_user)):
    if payload.category not in ITEM_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category")

    with db_session() as conn:
        if not payload.allow_duplicate:
            dup = conn.execute(
                """
                SELECT id, report_code FROM found_items
                WHERE user_id = ? AND lower(item_name) = lower(?) AND category = ? AND found_date = ? AND status != 'removed'
                """,
                (user["id"], payload.item_name.strip(), payload.category, payload.found_date),
            ).fetchone()
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Possible duplicate of existing report {dup['report_code']}.",
                )

        item_id = new_uuid()
        report_code = f"FND-F-{new_uuid()[:6].upper()}"
        now = now_iso()

        conn.execute(
            """
            INSERT INTO found_items (
              id, report_code, user_id, institution_id, item_name, category, description,
              found_date, approximate_time, found_location, institution_or_event,
              colour, brand, distinguishing_features, private_identifying_details,
              current_item_status, handover_location, status, is_demo, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'available', 0, ?, ?)
            """,
            (
                item_id,
                report_code,
                user["id"],
                user.get("institution_id"),
                payload.item_name.strip(),
                payload.category,
                payload.description.strip(),
                payload.found_date,
                payload.approximate_time,
                payload.found_location.strip(),
                payload.institution_or_event.strip(),
                payload.colour,
                payload.brand,
                payload.distinguishing_features,
                payload.private_identifying_details,
                payload.current_item_status,
                payload.handover_location,
                now,
                now,
            ),
        )

        if payload.image_base64:
            saved = save_base64_image(payload.image_base64, payload.image_mime_type, payload.image_filename)
            conn.execute(
                """
                INSERT INTO item_images (
                  id, item_type, found_item_id, storage_path, public_url, mime_type,
                  file_size_bytes, is_sensitive, created_at, updated_at
                ) VALUES (?, 'found', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_uuid(),
                    item_id,
                    saved["storage_path"],
                    saved["public_url"],
                    saved["mime_type"],
                    saved["file_size_bytes"],
                    1 if payload.category == "Identification cards" else 0,
                    now,
                    now,
                ),
            )

    ai_result = run_matching_coordinator("found", item_id)
    with db_session() as conn:
        row = dict(conn.execute("SELECT * FROM found_items WHERE id = ?", (item_id,)).fetchone())
        _attach_images(conn, [row], "found")

    return {"item": row, "ai_workflow": ai_result}


@router.get("/browse")
def browse_items(
    report_type: Optional[str] = Query(default="all"),
    category: Optional[str] = Query(default="all"),
    location: Optional[str] = Query(default=""),
    date: Optional[str] = Query(default=""),
    item_status: Optional[str] = Query(default="all"),
    search: Optional[str] = Query(default=""),
    viewer: Optional[dict] = Depends(get_optional_user),
):
    viewer_id = viewer["id"] if viewer else None
    viewer_role = viewer["role"] if viewer else None
    results: list[dict[str, Any]] = []

    with db_session() as conn:
        if report_type in ("all", "lost"):
            lost_rows = [dict(r) for r in conn.execute("SELECT * FROM lost_items WHERE status != 'removed' ORDER BY created_at DESC").fetchall()]
            _attach_images(conn, lost_rows, "lost")
            for item in lost_rows:
                item["event_date"] = item["lost_date"]
                item["location"] = item["lost_location"]
                results.append(item)

        if report_type in ("all", "found"):
            found_rows = [dict(r) for r in conn.execute("SELECT * FROM found_items WHERE status != 'removed' ORDER BY created_at DESC").fetchall()]
            _attach_images(conn, found_rows, "found")
            for item in found_rows:
                item["event_date"] = item["found_date"]
                item["location"] = item["found_location"]
                results.append(item)

    filtered: list[dict[str, Any]] = []
    q = (search or "").strip().lower()
    loc_q = (location or "").strip().lower()
    for it in results:
        if category and category != "all" and it["category"] != category:
            continue
        if item_status and item_status != "all" and it["status"] != item_status:
            continue
        if date and it["event_date"] != date:
            continue
        if loc_q and loc_q not in (it["location"] or "").lower() and loc_q not in (it["institution_or_event"] or "").lower():
            continue
        if q:
            hay = f"{it['item_name']} {it['description']} {it['category']} {it.get('colour') or ''} {it.get('brand') or ''} {it['location']}".lower()
            if q not in hay:
                continue
        filtered.append(sanitize_item_public(it, viewer_id, viewer_role))

    filtered.sort(key=lambda x: x["created_at"], reverse=True)
    return {"items": filtered, "total": len(filtered)}


@router.get("/my-reports")
def my_reports(user: dict = Depends(get_current_user)):
    uid = user["id"]
    with db_session() as conn:
        lost = [dict(r) for r in conn.execute("SELECT * FROM lost_items WHERE user_id = ? AND status != 'removed' ORDER BY created_at DESC", (uid,)).fetchall()]
        found = [dict(r) for r in conn.execute("SELECT * FROM found_items WHERE user_id = ? AND status != 'removed' ORDER BY created_at DESC", (uid,)).fetchall()]
        _attach_images(conn, lost, "lost")
        _attach_images(conn, found, "found")
    return {"lost_items": lost, "found_items": found}
