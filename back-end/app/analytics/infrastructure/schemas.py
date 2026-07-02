from pydantic import BaseModel, Field
from typing import Optional


class AnalyticsCreateSchema(BaseModel):
    total_alerts: int = 0
    weapons_detected: int = 0
    incidents_resolved: int = 0
    avg_response_time: float = 0.0


class AnalyticsUpdateSchema(BaseModel):
    total_alerts: Optional[int] = None
    weapons_detected: Optional[int] = None
    incidents_resolved: Optional[int] = None
    avg_response_time: Optional[float] = None


class AnalyticsReadSchema(BaseModel):
    id: int
    total_alerts: int
    weapons_detected: int
    incidents_resolved: int
    avg_response_time: float

    class Config:
        from_attributes = True
