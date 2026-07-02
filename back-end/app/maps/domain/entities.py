from dataclasses import dataclass
from typing import Optional


@dataclass
class Map:
    # Integer id managed by the DB (autoincrement starting at 1)
    id: Optional[int]
    latitude: float
    longitude: float
    label: str
    description: Optional[str] = None
    type: str = "INCIDENT"  # INCIDENT | CAMERA | PATROL

    def __init__(self, latitude: float, longitude: float, label: str, type: str = "INCIDENT", id: Optional[int] = None, **kwargs):
        self.id = id
        self.latitude = latitude
        self.longitude = longitude
        self.label = label
        self.type = type
        self.description = kwargs.get("description")
