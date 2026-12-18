from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.security import decode_token, get_current_user
from app.core.ws_manager import ws_manager
from app.database.session import SessionLocal, get_db
from app.models.interaction import Match
from app.models.message import Message
from app.models.user import User
from app.schemas.interaction import MessageCreateRequest
from app.services.notifications import create_notification

router = APIRouter(tags=["Messaging & WebSockets"])


def _get_authorized_match(db: Session, match_id: str, user_id: str) -> Match:
    match = db.query(Match).filter(Match.id == match_id, Match.is_active.is_(True)).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if user_id not in (match.user_a_id, match.user_b_id):
        raise HTTPException(status_code=403, detail="Not authorized for this conversation")
    return match


@router.get("/api/matches/{match_id}/messages")
def list_messages(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_authorized_match(db, match_id, current_user.id)
    rows = (
        db.query(Message)
        .filter(Message.match_id == match_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return {
        "messages": [
            {
                "id": m.id,
                "match_id": m.match_id,
                "sender_id": m.sender_id,
                "body": m.body,
                "message_type": m.message_type,
                "created_at": m.created_at.isoformat(),
            }
            for m in rows
        ]
    }


@router.post("/api/matches/{match_id}/messages")
async def send_message(
    match_id: str,
    payload: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = _get_authorized_match(db, match_id, current_user.id)
    msg = Message(
        match_id=match_id,
        sender_id=current_user.id,
        body=payload.body.strip(),
        message_type=payload.message_type,
    )
    db.add(msg)
    peer_id = match.user_b_id if match.user_a_id == current_user.id else match.user_a_id
    create_notification(db, peer_id, "new_message", "New message received", {"match_id": match_id})
    db.commit()
    db.refresh(msg)

    out = {
        "id": msg.id,
        "match_id": msg.match_id,
        "sender_id": msg.sender_id,
        "body": msg.body,
        "message_type": msg.message_type,
        "created_at": msg.created_at.isoformat(),
    }
    await ws_manager.broadcast_to_match(match_id, out)
    return out


@router.post("/api/matches/{match_id}/reveal")
def request_photo_reveal(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = _get_authorized_match(db, match_id, current_user.id)
    if current_user.id == match.user_a_id:
        match.photo_reveal_a = True
    else:
        match.photo_reveal_b = True
    db.commit()
    return {"mutual_revealed": bool(match.photo_reveal_a and match.photo_reveal_b)}


@router.websocket("/ws/chat/{match_id}")
async def websocket_chat(websocket: WebSocket, match_id: str, token: str = Query(...)):
    user_id = decode_token(token, expected_type="access")
    if not user_id:
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        match = db.query(Match).filter(Match.id == match_id, Match.is_active.is_(True)).first()
        if not match or user_id not in (match.user_a_id, match.user_b_id):
            await websocket.close(code=4403)
            return
    finally:
        db.close()

    await ws_manager.connect(match_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            text = str(data.get("body", "")).strip()
            msg_type = data.get("message_type", "text")
            if not text or len(text) > 2000:
                continue

            db = SessionLocal()
            try:
                msg = Message(match_id=match_id, sender_id=user_id, body=text, message_type=msg_type)
                db.add(msg)
                db.commit()
                db.refresh(msg)
                payload = {
                    "id": msg.id,
                    "match_id": msg.match_id,
                    "sender_id": msg.sender_id,
                    "body": msg.body,
                    "message_type": msg.message_type,
                    "created_at": msg.created_at.isoformat(),
                }
            finally:
                db.close()

            await ws_manager.broadcast_to_match(match_id, payload)
    except WebSocketDisconnect:
        ws_manager.disconnect(match_id, websocket)
