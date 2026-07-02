from sqlalchemy import Column, String, Float, DateTime
from app.core.database import Base
from datetime import datetime
import uuid


def gen_uuid():
    return str(uuid.uuid4())


class ReportModel(Base):
    __tablename__ = "reports"

    # Title and description added for mobile app
    title = Column(String, nullable=True)
    description = Column(String, nullable=True)

    id = Column(String, primary_key=True, default=gen_uuid)
    weapon_type = Column(String, nullable=False)
    status = Column(String, nullable=False, default="PENDING")
    # Use a callable so the default is evaluated at insert time
    timestamp = Column(String, nullable=False, default=lambda: str(datetime.utcnow()))
    location = Column(String, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    image_url = Column(String, nullable=True)
    reported_by = Column(String, nullable=True)
    assigned_to = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
