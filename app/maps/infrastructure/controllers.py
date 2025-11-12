from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.maps.infrastructure.schemas import MapCreateSchema, MapReadSchema, MapUpdateSchema
from app.maps.application.services import MapService
from app.maps.domain.entities import Map

router = APIRouter()


def get_map_service(db: Session = Depends(get_session)) -> MapService:
    return MapService(db)


@router.post("/", response_model=MapReadSchema)
def create_map(payload: MapCreateSchema, service: MapService = Depends(get_map_service)):
    map_obj = Map(
        latitude=payload.latitude,
        longitude=payload.longitude,
        label=payload.label,
        description=payload.description,
        type=payload.type.value,
    )
    return service.create_map(map_obj)


@router.get("/", response_model=List[MapReadSchema])
def list_maps(skip: int = 0, limit: int = 100, service: MapService = Depends(get_map_service)):
    return service.list(skip, limit)


@router.get("/{map_id}", response_model=MapReadSchema)
def get_map(map_id: int, service: MapService = Depends(get_map_service)):
    m = service.get(map_id)
    if not m:
        raise HTTPException(status_code=404, detail="Map not found")
    return m


@router.patch("/{map_id}", response_model=MapReadSchema)
def update_map(map_id: int, payload: MapUpdateSchema, service: MapService = Depends(get_map_service)):
    updated = service.update(map_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Map not found")
    return updated


@router.delete("/{map_id}")
def delete_map(map_id: int, service: MapService = Depends(get_map_service)):
    ok = service.delete(map_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Map not found")
    return {"deleted": True}
