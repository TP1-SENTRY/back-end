from typing import List, Optional
from app.maps.domain.entities import Map
from sqlalchemy.orm import Session
from app.maps.infrastructure import models as map_models


class MapService:
    def __init__(self, db: Session):
        self.db = db

    def create_map(self, map_obj: Map):
        kwargs = dict(
            latitude=map_obj.latitude,
            longitude=map_obj.longitude,
            label=map_obj.label,
            description=map_obj.description,
            type=map_obj.type,
        )
        if map_obj.id is not None:
            kwargs["id"] = map_obj.id

        db_model = map_models.MapModel(**kwargs)
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def get(self, map_id: int):
        return self.db.query(map_models.MapModel).filter(map_models.MapModel.id == map_id).first()

    def list(self, skip: int = 0, limit: int = 100):
        return self.db.query(map_models.MapModel).offset(skip).limit(limit).all()

    def update(self, map_id: int, **data):
        obj = self.get(map_id)
        if not obj:
            return None
        for k, v in data.items():
            if hasattr(obj, k) and v is not None:
                setattr(obj, k, v)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, map_id: int):
        obj = self.get(map_id)
        if not obj:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True
