from sqlalchemy import Column, Integer, Float, DateTime
from app.core.database import Base
from datetime import datetime


class AnalyticsModel(Base):
    __tablename__ = "analytics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    total_alerts = Column(Integer, default=0)
    weapons_detected = Column(Integer, default=0)
    incidents_resolved = Column(Integer, default=0)
    avg_response_time = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
