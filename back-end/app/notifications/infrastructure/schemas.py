from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class NotificationCreateSchema(BaseModel):
    report_id: Optional[str] = None
    title: str
    body: str
    weapon_type: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    source_type: Optional[str] = None
    source_id: Optional[str] = None


class NotificationReadSchema(BaseModel):
    id: int
    report_id: Optional[str]
    source_type: Optional[str]
    source_id: Optional[str]
    title: str
    body: str
    weapon_type: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class DeviceTokenRegisterSchema(BaseModel):
    token: str
    platform: Optional[str] = None


class DeviceTokenReadSchema(BaseModel):
    id: int
    user_id: int
    token: str
    platform: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
