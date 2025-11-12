from dataclasses import dataclass
from typing import Optional


@dataclass
class Analytics:
    # Integer id managed by the DB (autoincrement starting at 1)
    id: Optional[int]
    total_alerts: int = 0
    weapons_detected: int = 0
    incidents_resolved: int = 0
    avg_response_time: float = 0.0
    updated_at: Optional[str] = None

    def __init__(self, id: Optional[int] = None, **kwargs):
        self.id = id
        self.total_alerts = kwargs.get("total_alerts", 0)
        self.weapons_detected = kwargs.get("weapons_detected", 0)
        self.incidents_resolved = kwargs.get("incidents_resolved", 0)
        self.avg_response_time = kwargs.get("avg_response_time", 0.0)
        self.updated_at = kwargs.get("updated_at")
