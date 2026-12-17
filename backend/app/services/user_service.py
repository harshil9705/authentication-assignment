from sqlalchemy.orm import Session

from app.models import User
from app.repositories.user_repository import UserRepository


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def update_profile(self, user: User, name: str) -> User:
        user.name = name
        self.db.commit()
        self.db.refresh(user)  # pick up the DB-generated updated_at
        return user

    def list_users(self, page: int, page_size: int) -> tuple[list[User], int]:
        return self.users.list_page(offset=(page - 1) * page_size, limit=page_size)
