from pydantic import BaseModel, Field
from typing import Optional
from app.maps.domain.enums import MapType


class MapCreateSchema(BaseModel):
    latitude: float = Field(...)
    longitude: float = Field(...)
    label: str = Field(...)
    description: Optional[str] = None
    type: MapType = MapType.INCIDENT


class MapUpdateSchema(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    label: Optional[str] = None
    description: Optional[str] = None
    type: Optional[MapType] = None


class MapReadSchema(BaseModel):
    id: int
    latitude: float
    longitude: float
    label: str
    description: Optional[str] = None
    type: MapType

    class Config:
        from_attributes = True
