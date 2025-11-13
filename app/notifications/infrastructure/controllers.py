from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.notifications.infrastructure.schemas import NotificationCreateSchema, NotificationReadSchema
from app.notifications.application.services import NotificationService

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
