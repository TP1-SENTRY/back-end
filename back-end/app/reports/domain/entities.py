from dataclasses import dataclass
from app.shared.domain.base_entity import TimestampedEntity
from typing import Optional


@dataclass
class Report(TimestampedEntity):
    weapon_type: str
    status: str = "PENDING"
    timestamp: str = ""
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    reported_by: Optional[str] = None
    assigned_to: Optional[str] = None

    def __init__(self, weapon_type: str, status: str = "PENDING", timestamp: str = "", **kwargs):
        super().__init__(kwargs.get("id"))
        self.title = kwargs.get("title")
        self.description = kwargs.get("description")
        self.weapon_type = weapon_type
        self.status = status
        self.timestamp = timestamp
        self.location = kwargs.get("location")
        self.latitude = kwargs.get("latitude")
        self.longitude = kwargs.get("longitude")
        self.image_url = kwargs.get("image_url")
        self.reported_by = kwargs.get("reported_by")
        self.assigned_to = kwargs.get("assigned_to")
