from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.database import SessionLocal, get_session
from sqlalchemy.orm import Session
from app.users.infrastructure import models as user_models
from app.users.infrastructure.schemas import UserCreateSchema, UserReadSchema, UserUpdateSchema
from app.users.application.services import UserService

router = APIRouter()

# Simple repository using SQLAlchemy session within controller for brevity
class SQLUserRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, user):
        # Do not pass id when None so DB autoincrements it
        kwargs = dict(
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            phone_number=user.phone_number,
            location=user.location,
            notifications_enabled=user.notifications_enabled,
            profile_image_url=user.profile_image_url,
        )
        if user.id is not None:
            kwargs["id"] = user.id

        db_model = user_models.UserModel(**kwargs)
        self.db.add(db_model)
        self.db.commit()
        self.db.refresh(db_model)
        return db_model

    def get(self, user_id: int):
        return self.db.query(user_models.UserModel).filter(user_models.UserModel.id == user_id).first()

    def list(self, skip: int = 0, limit: int = 100):
        return self.db.query(user_models.UserModel).offset(skip).limit(limit).all()

    def update(self, user_id: int, **data):
        db_obj = self.get(user_id)
        if not db_obj:
            return None
        for k, v in data.items():
            if hasattr(db_obj, k) and v is not None:
                setattr(db_obj, k, v)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def delete(self, user_id: int):
        obj = self.get(user_id)
        if not obj:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True


# Dependency to provide repository
def get_user_service(db: Session = Depends(get_session)) -> UserService:
    repo = SQLUserRepository(db)
    return UserService(repo)


@router.post("/", response_model=UserReadSchema)
def create_user(payload: UserCreateSchema, service: UserService = Depends(get_user_service)):
    existing = service.repo.db.query(user_models.UserModel).filter(user_models.UserModel.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = service.create_user(full_name=payload.full_name, email=str(payload.email), role=payload.role)
    return user


@router.get("/", response_model=List[UserReadSchema])
def list_users(skip: int = 0, limit: int = 100, service: UserService = Depends(get_user_service)):
    return service.list_users(skip, limit)


@router.get("/{user_id}", response_model=UserReadSchema)
def get_user(user_id: int, service: UserService = Depends(get_user_service)):
    user = service.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserReadSchema)
def update_user(user_id: int, payload: UserUpdateSchema, service: UserService = Depends(get_user_service)):
    updated = service.update_user(user_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="User not found")
    return updated


@router.delete("/{user_id}")
def delete_user(user_id: int, service: UserService = Depends(get_user_service)):
    ok = service.delete_user(user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="User not found")
    return {"deleted": True}
