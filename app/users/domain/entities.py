from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    # Integer id managed by the DB (autoincrement starting at 1)
    id: Optional[int]
    full_name: str
    email: str
    role: Optional[str]
    phone_number: Optional[str] = None
    location: Optional[str] = None
    notifications_enabled: bool = True
    profile_image_url: Optional[str] = None

    def __init__(self, full_name: str, email: str, role: Optional[str] = None, id: Optional[int] = None, **kwargs):
        self.id = id
        self.full_name = full_name
        self.email = email
        self.role = role
        self.phone_number = kwargs.get("phone_number")
        self.location = kwargs.get("location")
        self.notifications_enabled = kwargs.get("notifications_enabled", True)
        self.profile_image_url = kwargs.get("profile_image_url")
