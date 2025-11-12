from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.reports.infrastructure.schemas import ReportCreateSchema, ReportReadSchema, ReportUpdateSchema
from app.reports.application.services import ReportService
from app.reports.domain.entities import Report

router = APIRouter()


def get_report_service(db: Session = Depends(get_session)) -> ReportService:
    return ReportService(db)


@router.post("/", response_model=ReportReadSchema)
def create_report(payload: ReportCreateSchema, service: ReportService = Depends(get_report_service)):
    report = Report(
        weapon_type=payload.weapon_type,
        timestamp=payload.timestamp,
        location=payload.location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        image_url=payload.image_url,
        reported_by=payload.reported_by,
    )
    return service.create_report(report)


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


@router.delete("/{report_id}")
def delete_report(report_id: str, service: ReportService = Depends(get_report_service)):
    ok = service.delete(report_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"deleted": True}
