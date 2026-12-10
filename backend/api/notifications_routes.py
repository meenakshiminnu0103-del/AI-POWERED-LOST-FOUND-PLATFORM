"""Notifications and real-time SSE streaming routes."""
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from backend.agents.notification_agent import register_stream, unregister_stream
from backend.models.database import db_session, now_iso
from backend.services.auth_service import decode_access_token, get_current_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
def list_notifications(user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 50",
            (user["id"],),
        ).fetchall()
    items = []
    unread_count = 0
    for r in rows:
        d = dict(r)
        d["is_read"] = bool(d["is_read"])
        if not d["is_read"]:
            unread_count += 1
        items.append(d)
    return {"notifications": items, "unread_count": unread_count}


@router.post("/{notif_id}/read")
def mark_read(notif_id: str, user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "UPDATE notifications SET is_read = 1, updated_at = ? WHERE id = ? AND user_id = ?",
            (now_iso(), notif_id, user["id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Notification not found")
    return {"status": "read"}


@router.post("/read-all")
def mark_all_read(user: dict = Depends(get_current_user)):
    with db_session() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1, updated_at = ? WHERE user_id = ? AND is_read = 0",
            (now_iso(), user["id"]),
        )
    return {"status": "all_read"}


@router.get("/stream")
async def stream_notifications(token: str = Query(...)):
    payload = decode_access_token(token)
    user_id = payload["sub"]
    q = register_stream(user_id)

    async def event_generator():
        try:
            yield "event: connected\ndata: {\"status\": \"listening\"}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=20.0)
                    yield f"event: notification\ndata: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            unregister_stream(user_id, q)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
