from fastapi import APIRouter, Depends, HTTPException, Body
from typing import List, Optional
from app.users.infrastructure.schemas import RoleUpdateSchema
from app.core.database import SessionLocal, get_session
from sqlalchemy.orm import Session
from app.users.infrastructure import models as user_models
from app.users.infrastructure.schemas import UserCreateSchema, UserReadSchema, UserUpdateSchema
from app.users.application.services import UserService
from app.users.domain.enums import UserRole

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
    
    def find_by_name(self, name: str):
        # case-insensitive substring match on full_name
        pattern = f"%{name}%"
        return self.db.query(user_models.UserModel).filter(user_models.UserModel.full_name.ilike(pattern)).all()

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


def _sanitize_user_role_obj(db_obj):
    """
    Ensure the DB object's role is one of the allowed UserRole values.
    If not, coerce to SECURITY to keep responses valid.
    This mutates the object in-memory but does not commit to DB.
    """
    try:
        valid = {r.value for r in UserRole}
        # allow None role (first-time users); only coerce invalid non-empty roles
        cur = getattr(db_obj, 'role', None)
        if cur is not None and cur not in valid:
            db_obj.role = UserRole.SECURITY.value
    except Exception:
        # in case of unexpected shape, set to SECURITY
        try:
            db_obj.role = UserRole.SECURITY.value
        except Exception:
            pass


@router.post("/", response_model=UserReadSchema)
def create_user(payload: UserCreateSchema, service: UserService = Depends(get_user_service)):
    existing = service.repo.db.query(user_models.UserModel).filter(user_models.UserModel.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = service.create_user(full_name=payload.full_name, email=str(payload.email), role=payload.role)
    # sanitize role on return
    _sanitize_user_role_obj(user)
    return user


@router.get("/", response_model=List[UserReadSchema])
def list_users(skip: int = 0, limit: int = 100, name: Optional[str] = None, service: UserService = Depends(get_user_service)):
    # sanitize inputs
    try:
        skip = int(skip)
    except Exception:
        skip = 0
    try:
        limit = int(limit)
    except Exception:
        limit = 100

    if name:
        users = service.find_users_by_name(name)
        for u in users:
            _sanitize_user_role_obj(u)
        return users

    users = service.list_users(skip, limit)
    for u in users:
        _sanitize_user_role_obj(u)
    return users


@router.get('/by-name/{name}', response_model=List[UserReadSchema])
def get_users_by_name(name: str, service: UserService = Depends(get_user_service)):
    users = service.find_users_by_name(name)
    for u in users:
        _sanitize_user_role_obj(u)
    return users


@router.patch('/{user_id}/role', response_model=UserReadSchema)
def update_user_role(user_id: int, payload: RoleUpdateSchema = Body(...), service: UserService = Depends(get_user_service)):
    # payload validated as RoleUpdateSchema (UserRole enum)
    role = payload.role.value if hasattr(payload.role, 'value') else str(payload.role)
    updated = service.update_user_role(user_id, role)
    if not updated:
        raise HTTPException(status_code=404, detail='User not found')
    _sanitize_user_role_obj(updated)
    return updated


@router.get("/{user_id}", response_model=UserReadSchema)
def get_user(user_id: int, service: UserService = Depends(get_user_service)):
    user = service.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    _sanitize_user_role_obj(user)
    return user


@router.patch("/{user_id}", response_model=UserReadSchema)
def update_user(user_id: int, payload: UserUpdateSchema, service: UserService = Depends(get_user_service)):
    updated = service.update_user(user_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="User not found")
    _sanitize_user_role_obj(updated)
    return updated


@router.delete("/{user_id}")
def delete_user(user_id: int, service: UserService = Depends(get_user_service)):
    ok = service.delete_user(user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="User not found")
    return {"deleted": True}
