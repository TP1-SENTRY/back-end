from sqlalchemy.orm import Session
from app.notifications.infrastructure import models as notif_models
from app.notifications.infrastructure.schemas import NotificationCreateSchema
from firebase_admin import messaging
from app.core.security import _init_firebase
from typing import Optional


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def create_notification(self, payload: NotificationCreateSchema):
        db_model = notif_models.NotificationModel(
            report_id=payload.report_id,
            source_type=payload.source_type,
            source_id=payload.source_id,
            title=payload.title,
            body=payload.body,
            weapon_type=payload.weapon_type,
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def list(self, skip: int = 0, limit: int = 100):
        return self.db.query(notif_models.NotificationModel).offset(skip).limit(limit).all()

    def get(self, notification_id: int):
        return self.db.query(notif_models.NotificationModel).filter(notif_models.NotificationModel.id == notification_id).first()

    def mark_read(self, notification_id: int):
        obj = self.get(notification_id)
        if not obj:
            return None
        obj.status = "READ"
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, notification_id: int):
        obj = self.get(notification_id)
        if not obj:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True

    def send_topic_notification(self, topic: str, title: str, body: str, data: Optional[dict] = None):
        # Build message and send via Firebase Cloud Messaging to a topic
        try:
            _init_firebase()
        except Exception:
            # If firebase cannot be initialized, raise to caller
            raise
        message = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            topic=topic,
            data={k: str(v) for k, v in (data or {}).items()},
        )
        # messaging.send may raise exceptions if firebase not configured
        res = messaging.send(message)
        return res
