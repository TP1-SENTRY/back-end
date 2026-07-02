from fastapi import APIRouter, Depends, HTTPException
from app.users.infrastructure.models import UserModel
from app.users.domain.enums import UserRole
from datetime import datetime
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.notifications.infrastructure.schemas import (
    NotificationCreateSchema,
    NotificationReadSchema,
    DeviceTokenRegisterSchema,
    DeviceTokenReadSchema,
)
from app.notifications.application.services import NotificationService
from app.core.security import get_current_user_from_firebase

router = APIRouter()


def get_notification_service(db: Session = Depends(get_session)) -> NotificationService:
    return NotificationService(db)


@router.post("/", response_model=NotificationReadSchema)
def create_notification(payload: NotificationCreateSchema, service: NotificationService = Depends(get_notification_service)):
    return service.create_notification(payload)


@router.get("/", response_model=List[NotificationReadSchema])
def list_notifications(skip: int = 0, limit: int = 100, service: NotificationService = Depends(get_notification_service)):
    return service.list(skip, limit)


@router.get("/{notification_id}", response_model=NotificationReadSchema)
def get_notification(notification_id: int, service: NotificationService = Depends(get_notification_service)):
    n = service.get(notification_id)
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    return n


@router.patch("/{notification_id}", response_model=NotificationReadSchema)
def mark_read(notification_id: int, service: NotificationService = Depends(get_notification_service)):
    updated = service.mark_read(notification_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Notification not found")
    return updated


@router.delete("/{notification_id}")
def delete_notification(notification_id: int, service: NotificationService = Depends(get_notification_service)):
    ok = service.delete(notification_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"deleted": True}


@router.delete("/")
def clear_notifications(service: NotificationService = Depends(get_notification_service)):
    """Delete all notifications. Intended for admin or local use (no per-user scoping currently)."""
    deleted = service.delete_all()
    return {"deleted": True, "count": deleted}


# === Device Token Endpoints ===
@router.post("/register-device-token", response_model=DeviceTokenReadSchema)
def register_device_token(
    payload: DeviceTokenRegisterSchema,
    service: NotificationService = Depends(get_notification_service),
    firebase_user=Depends(get_current_user_from_firebase),
):
    email = firebase_user.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="No email in Firebase token")
    dt = service.register_device_token(payload, email)
    if not dt:
        # If user does not exist yet, create a default user for this gmail account
        db = service.db
        user = db.query(UserModel).filter(UserModel.email == email).first()
        if not user:
            user = UserModel(email=email, full_name=firebase_user.get('name') or '', role=UserRole.SECURITY.value, created_at=datetime.utcnow())
            db.add(user)
            db.commit()
            db.refresh(user)
        # Retry registering the device token
        dt = service.register_device_token(payload, email)
        if not dt:
            raise HTTPException(status_code=500, detail="Failed to register device token")
    return dt


@router.get("/device-tokens", response_model=List[DeviceTokenReadSchema])
def list_device_tokens(
    service: NotificationService = Depends(get_notification_service),
    firebase_user=Depends(get_current_user_from_firebase),
):
    email = firebase_user.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="No email in Firebase token")
    return service.list_device_tokens(email)
