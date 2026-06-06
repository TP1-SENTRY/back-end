from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.reports.infrastructure.schemas import ReportCreateSchema, ReportReadSchema, ReportUpdateSchema
from app.reports.application.services import ReportService
from app.reports.domain.entities import Report
from app.core.security import get_current_user_from_firebase
from app.notifications.application.services import NotificationService
from app.notifications.infrastructure.schemas import NotificationCreateSchema

router = APIRouter()


def get_report_service(db: Session = Depends(get_session)) -> ReportService:
    return ReportService(db)


@router.post("/", response_model=ReportReadSchema)
def create_report(
    payload: ReportCreateSchema,
    current_user: dict = Depends(get_current_user_from_firebase),
    service: ReportService = Depends(get_report_service),
):
    # current_user contains decoded Firebase token claims, e.g. current_user['uid']
    # Prefer to record the human-readable name of the reporter if available
    reporter_name = current_user.get('name') or current_user.get('email') or current_user.get('uid')

    report = Report(
        title=payload.title,
        description=payload.description,
        weapon_type=payload.weapon_type,
        timestamp=payload.timestamp,
        location=payload.location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        image_url=payload.image_url,
        reported_by=reporter_name,
    )
    created = service.create_report(report)

    # Create and send notification to Firebase topic 'alerts'
    try:
        notif_service = NotificationService(service.db)
        title = f"Alerta: {created.weapon_type} detectado"
        body = f"{created.weapon_type} detected at {created.location or ''} on {created.timestamp}"
        notif_payload = NotificationCreateSchema(
            report_id=str(created.id),
            source_type="REPORT",
            source_id=str(created.id),
            title=title,
            body=body,
            weapon_type=created.weapon_type,
            latitude=created.latitude,
            longitude=created.longitude,
        )
        notif = notif_service.create_notification(notif_payload)
        # send FCM to topic 'alerts' (clients should subscribe to this topic)
        try:
            notif_service.send_topic_notification(
                topic="alerts",
                title=title,
                body=body,
                data={
                    "report_id": str(created.id),
                    "weapon_type": created.weapon_type,
                    "timestamp": created.timestamp,
                },
            )
        except Exception:
            # If sending fails, we keep the notification record (status=SENT by default)
            pass

    except Exception:
        # Don't block report creation if notifications fail
        pass

    return created


@router.get("/", response_model=List[ReportReadSchema])
def list_reports(skip: int = 0, limit: int = 100, service: ReportService = Depends(get_report_service)):
    return service.list(skip, limit)


@router.get("/{report_id}", response_model=ReportReadSchema)
def get_report(report_id: str, service: ReportService = Depends(get_report_service)):
    r = service.get(report_id)
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    return r


@router.patch("/{report_id}", response_model=ReportReadSchema)
def update_report(report_id: str, payload: ReportUpdateSchema, service: ReportService = Depends(get_report_service)):
    updated = service.update(report_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Report not found")
    return updated


@router.delete("/all")
def delete_all_reports(
    current_user: dict = Depends(get_current_user_from_firebase),
    service: ReportService = Depends(get_report_service),
):
    count = service.delete_all()
    return {"deleted": count}


@router.delete("/{report_id}")
def delete_report(report_id: str, service: ReportService = Depends(get_report_service)):
    ok = service.delete(report_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"deleted": True}
