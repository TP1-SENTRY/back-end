from typing import List, Optional
from app.users.domain.entities import User
from app.users.domain.enums import UserRole
from app.users.domain.repository import IUserRepository


class UserService:
    def __init__(self, repo: IUserRepository):
        self.repo = repo

    def create_user(self, full_name: str, email: str, role: Optional[UserRole] = None, **kwargs) -> User:
        role_val = role.value if role is not None else None
        user = User(full_name=full_name, email=email, role=role_val, **kwargs)
        return self.repo.create(user)

    def get_user(self, user_id: int) -> Optional[User]:
        return self.repo.get(user_id)

    def list_users(self, skip=0, limit=100) -> List[User]:
        # Basic sanitization
        if skip is None or skip < 0:
            skip = 0
        if limit is None or limit <= 0:
            limit = 100
        if limit > 1000:
            limit = 1000
        return self.repo.list(skip, limit)

    def find_users_by_name(self, name: str) -> List[User]:
        return self.repo.find_by_name(name)

    def update_user_role(self, user_id: int, role: str) -> Optional[User]:
        # Delegate to repo.update which supports role attribute
        return self.repo.update(user_id, role=role)

    def update_user(self, user_id: int, **data) -> Optional[User]:
        return self.repo.update(user_id, **data)

    def delete_user(self, user_id: int) -> bool:
        return self.repo.delete(user_id)
