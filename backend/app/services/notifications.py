import json
from sqlalchemy.orm import Session
from app.models.notification import Notification


def create_notification(db: Session, user_id: str, ntype: str, title: str, payload: dict | None = None):
    notif = Notification(
        user_id=user_id,
        type=ntype,
        title=title,
        payload_json=json.dumps(payload or {}),
    )
    db.add(notif)
    return notif
