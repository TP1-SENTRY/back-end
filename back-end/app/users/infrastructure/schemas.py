from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from app.users.domain.enums import UserRole


class UserCreateSchema(BaseModel):
    full_name: str = Field(...)
    email: EmailStr
    role: Optional[UserRole] = None
    phone_number: Optional[str] = None
    location: Optional[str] = None
    notifications_enabled: Optional[bool] = True
    profile_image_url: Optional[str] = None


class UserUpdateSchema(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    phone_number: Optional[str] = None
    location: Optional[str] = None
    notifications_enabled: Optional[bool] = None
    profile_image_url: Optional[str] = None


class RoleUpdateSchema(BaseModel):
    role: UserRole


class UserReadSchema(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: Optional[UserRole] = None
    phone_number: Optional[str] = None
    location: Optional[str] = None
    notifications_enabled: bool = True
    profile_image_url: Optional[str] = None

    class Config:
        from_attributes = True
