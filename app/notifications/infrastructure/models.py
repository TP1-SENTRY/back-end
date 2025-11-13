from sqlalchemy import Column, Integer, String, Float, DateTime
from app.core.database import Base
from datetime import datetime


class NotificationModel(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # Optional link to a report (kept for backward compatibility)
    report_id = Column(String, nullable=True)
    # Hybrid source fields: explicit source type and id for flexibility
    source_type = Column(String, nullable=True)
    source_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    body = Column(String, nullable=False)
    weapon_type = Column(String, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    status = Column(String, nullable=False, default="SENT")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
