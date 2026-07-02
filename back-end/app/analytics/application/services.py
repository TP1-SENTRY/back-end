from typing import List, Optional
from app.analytics.domain.entities import Analytics
from sqlalchemy.orm import Session
from app.analytics.infrastructure import models as analytics_models


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def create_analytics(self, analytics_obj: Analytics):
        kwargs = dict(
            total_alerts=analytics_obj.total_alerts,
            weapons_detected=analytics_obj.weapons_detected,
            incidents_resolved=analytics_obj.incidents_resolved,
            avg_response_time=analytics_obj.avg_response_time,
        )
        if analytics_obj.id is not None:
            kwargs["id"] = analytics_obj.id

        db_model = analytics_models.AnalyticsModel(**kwargs)
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def get(self, analytics_id: int):
        return self.db.query(analytics_models.AnalyticsModel).filter(analytics_models.AnalyticsModel.id == analytics_id).first()

    def list(self, skip: int = 0, limit: int = 100):
        return self.db.query(analytics_models.AnalyticsModel).offset(skip).limit(limit).all()

    def update(self, analytics_id: int, **data):
        obj = self.get(analytics_id)
        if not obj:
            return None
        for k, v in data.items():
            if hasattr(obj, k) and v is not None:
                setattr(obj, k, v)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, analytics_id: int):
        obj = self.get(analytics_id)
        if not obj:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True
