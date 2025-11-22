from pydantic import BaseModel, Field
from typing import Optional


class ReportCreateSchema(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    weapon_type: str
    timestamp: str
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    reported_by: Optional[str] = None


class ReportUpdateSchema(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    # Allow updating location and coordinates from client
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    weapon_type: Optional[str] = None


class ReportReadSchema(BaseModel):
    id: str
    title: Optional[str] = None
    description: Optional[str] = None
    weapon_type: str
    status: str
    timestamp: str
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    reported_by: Optional[str] = None
    assigned_to: Optional[str] = None

    class Config:
        from_attributes = True
