from enum import Enum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    SECURITY = "SECURITY"
    SUPERVISOR = "SUPERVISOR"
