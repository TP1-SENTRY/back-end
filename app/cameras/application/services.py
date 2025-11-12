from typing import List, Optional
from app.cameras.domain.entities import Camera
from sqlalchemy.orm import Session
from app.cameras.infrastructure import models as camera_models


class CameraService:
    def __init__(self, db: Session):
        self.db = db

    def create_camera(self, camera: Camera):
        kwargs = dict(
            name=camera.name,
            type=camera.type,
            ip_address=camera.ip_address,
            connected=camera.connected,
            last_active=camera.last_active,
            stream_url=camera.stream_url,
        )
        if camera.id is not None:
            kwargs["id"] = camera.id

        db_model = camera_models.CameraModel(**kwargs)
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def get(self, camera_id: int):
        return self.db.query(camera_models.CameraModel).filter(camera_models.CameraModel.id == camera_id).first()

    def list(self, skip: int = 0, limit: int = 100):
        return self.db.query(camera_models.CameraModel).offset(skip).limit(limit).all()

    def update(self, camera_id: int, **data):
        obj = self.get(camera_id)
        if not obj:
            return None
        for k, v in data.items():
            if hasattr(obj, k) and v is not None:
                setattr(obj, k, v)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, camera_id: int):
        obj = self.get(camera_id)
        if not obj:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True
