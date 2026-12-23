from app.core.errors import ConflictError, NotFoundError
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserUpdate


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def get_by_id(self, user_id: str) -> User:
        user = self.repo.get_by_id(user_id)

        if user is None:
            raise NotFoundError(f"User {user_id} Not Found")

        return user

    def list(self, offset: int = 0, limit: int = 20) -> list[User]:
        return list(self.repo.list(offset, limit))

    def create(self, data: UserCreate) -> User:
        if self.repo.get_by_email(data.email):
            raise ConflictError("email already registered")

        user = User(**data.model_dump())

        return self.repo.add(user)

    def update(self, user_id: str, data: UserUpdate) -> User:
        user = self.get_by_id(user_id)
        changes = data.model_dump(exclude_unset=True)

        if (
            "email" in changes
            and changes["email"] != user.email
            and self.repo.get_by_email(changes["email"])
        ):
            raise ConflictError("email already registered")

        for field, value in changes.items():
            setattr(user, field, value)

        return self.repo.add(user)

    def delete(self, user_id: str) -> None:
        user = self.get_by_id(user_id)
        return self.repo.delete(user)
