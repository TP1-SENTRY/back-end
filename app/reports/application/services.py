from typing import List, Optional
from app.reports.domain.entities import Report
from sqlalchemy.orm import Session
from app.reports.infrastructure import models as report_models


class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def create_report(self, report: Report):
        db_model = report_models.ReportModel(
            id=report.id,
            title=report.title,
            description=report.description,
            weapon_type=report.weapon_type,
            status=report.status,
            timestamp=report.timestamp,
            location=report.location,
            latitude=report.latitude,
            longitude=report.longitude,
            image_url=report.image_url,
            reported_by=report.reported_by,
            assigned_to=report.assigned_to,
        )
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def get(self, report_id: str):
        return self.db.query(report_models.ReportModel).filter(report_models.ReportModel.id == report_id).first()

    def list(self, skip: int = 0, limit: int = 100):
        return self.db.query(report_models.ReportModel).offset(skip).limit(limit).all()

    def update(self, report_id: str, **data):
        obj = self.get(report_id)
        if not obj:
            return None
        for k, v in data.items():
            if hasattr(obj, k) and v is not None:
                setattr(obj, k, v)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, report_id: str):
        obj = self.get(report_id)
        if not obj:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True

    def delete_all(self) -> int:
        count = self.db.query(report_models.ReportModel).delete()
        self.db.commit()
        return count
