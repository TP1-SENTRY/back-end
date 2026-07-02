from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.analytics.infrastructure.schemas import AnalyticsCreateSchema, AnalyticsReadSchema, AnalyticsUpdateSchema
from app.analytics.application.services import AnalyticsService
from app.analytics.domain.entities import Analytics

router = APIRouter()


def get_analytics_service(db: Session = Depends(get_session)) -> AnalyticsService:
    return AnalyticsService(db)


@router.post("/", response_model=AnalyticsReadSchema)
def create_analytics(payload: AnalyticsCreateSchema, service: AnalyticsService = Depends(get_analytics_service)):
    analytics = Analytics(
        total_alerts=payload.total_alerts,
        weapons_detected=payload.weapons_detected,
        incidents_resolved=payload.incidents_resolved,
        avg_response_time=payload.avg_response_time,
    )
    return service.create_analytics(analytics)


@router.get("/", response_model=List[AnalyticsReadSchema])
def list_analytics(skip: int = 0, limit: int = 100, service: AnalyticsService = Depends(get_analytics_service)):
    return service.list(skip, limit)


@router.get("/{analytics_id}", response_model=AnalyticsReadSchema)
def get_analytics(analytics_id: int, service: AnalyticsService = Depends(get_analytics_service)):
    a = service.get(analytics_id)
    if not a:
        raise HTTPException(status_code=404, detail="Analytics not found")
    return a


@router.patch("/{analytics_id}", response_model=AnalyticsReadSchema)
def update_analytics(analytics_id: int, payload: AnalyticsUpdateSchema, service: AnalyticsService = Depends(get_analytics_service)):
    updated = service.update(analytics_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Analytics not found")
    return updated


@router.delete("/{analytics_id}")
def delete_analytics(analytics_id: int, service: AnalyticsService = Depends(get_analytics_service)):
    ok = service.delete(analytics_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Analytics not found")
    return {"deleted": True}
