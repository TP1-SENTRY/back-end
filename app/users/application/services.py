from typing import List, Optional
from app.users.domain.entities import User
from app.users.domain.enums import UserRole
from app.users.domain.repository import IUserRepository


class UserService:
    def __init__(self, repo: IUserRepository):
        self.repo = repo

    def create_user(self, full_name: str, email: str, role: UserRole, **kwargs) -> User:
        user = User(full_name=full_name, email=email, role=role.value, **kwargs)
        return self.repo.create(user)

    def get_user(self, user_id: int) -> Optional[User]:
        return self.repo.get(user_id)

    def list_users(self, skip=0, limit=100) -> List[User]:
        return self.repo.list(skip, limit)

    def update_user(self, user_id: int, **data) -> Optional[User]:
        return self.repo.update(user_id, **data)

    def delete_user(self, user_id: int) -> bool:
        return self.repo.delete(user_id)
