from dataclasses import dataclass
from typing import Optional
import uuid
from datetime import datetime

@dataclass
class BaseEntity:
    id: str

    def __init__(self, id: Optional[str] = None):
        self.id = id or str(uuid.uuid4())


@dataclass
class TimestampedEntity(BaseEntity):
    created_at: datetime
    updated_at: datetime

    def __init__(self, id: Optional[str] = None):
        super().__init__(id)
        dt = datetime.utcnow()
        self.created_at = dt
        self.updated_at = dt
