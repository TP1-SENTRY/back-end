from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import get_session
from sqlalchemy.orm import Session
from app.cameras.infrastructure.schemas import CameraCreateSchema, CameraReadSchema, CameraUpdateSchema
from app.cameras.application.services import CameraService
from app.cameras.domain.entities import Camera

router = APIRouter()


def get_camera_service(db: Session = Depends(get_session)) -> CameraService:
    return CameraService(db)


@router.post("/", response_model=CameraReadSchema)
def create_camera(payload: CameraCreateSchema, service: CameraService = Depends(get_camera_service)):
    camera = Camera(
        name=payload.name,
        type=payload.type.value,
        ip_address=payload.ip_address,
        connected=payload.connected,
        last_active=payload.last_active,
        stream_url=payload.stream_url,
    )
    return service.create_camera(camera)


@router.get("/", response_model=List[CameraReadSchema])
def list_cameras(skip: int = 0, limit: int = 100, service: CameraService = Depends(get_camera_service)):
    return service.list(skip, limit)


@router.get("/{camera_id}", response_model=CameraReadSchema)
def get_camera(camera_id: int, service: CameraService = Depends(get_camera_service)):
    c = service.get(camera_id)
    if not c:
        raise HTTPException(status_code=404, detail="Camera not found")
    return c


@router.patch("/{camera_id}", response_model=CameraReadSchema)
def update_camera(camera_id: int, payload: CameraUpdateSchema, service: CameraService = Depends(get_camera_service)):
    updated = service.update(camera_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Camera not found")
    return updated


@router.delete("/{camera_id}")
def delete_camera(camera_id: int, service: CameraService = Depends(get_camera_service)):
    ok = service.delete(camera_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {"deleted": True}
