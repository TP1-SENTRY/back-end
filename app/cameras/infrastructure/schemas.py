from pydantic import BaseModel, Field
from typing import Optional
from app.cameras.domain.enums import CameraType


class CameraCreateSchema(BaseModel):
    name: str = Field(...)
    type: CameraType
    ip_address: Optional[str] = None
    connected: Optional[bool] = False
    last_active: Optional[str] = None
    stream_url: Optional[str] = None


class CameraUpdateSchema(BaseModel):
    name: Optional[str] = None
    type: Optional[CameraType] = None
    ip_address: Optional[str] = None
    connected: Optional[bool] = None
    last_active: Optional[str] = None
    stream_url: Optional[str] = None


class CameraReadSchema(BaseModel):
    id: int
    name: str
    type: CameraType
    ip_address: Optional[str] = None
    connected: bool = False
    last_active: Optional[str] = None
    stream_url: Optional[str] = None

    class Config:
        from_attributes = True
