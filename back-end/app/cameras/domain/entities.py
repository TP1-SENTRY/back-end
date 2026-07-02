from dataclasses import dataclass
from typing import Optional


@dataclass
class Camera:
    # Integer id managed by the DB (autoincrement starting at 1)
    id: Optional[int]
    name: str
    type: str  # LOCAL | IP
    ip_address: Optional[str] = None
    connected: bool = False
    last_active: Optional[str] = None
    stream_url: Optional[str] = None

    def __init__(self, name: str, type: str, id: Optional[int] = None, **kwargs):
        self.id = id
        self.name = name
        self.type = type
        self.ip_address = kwargs.get("ip_address")
        self.connected = kwargs.get("connected", False)
        self.last_active = kwargs.get("last_active")
        self.stream_url = kwargs.get("stream_url")
