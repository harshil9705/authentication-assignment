"""Create an admin account, or promote an existing user to admin.

python -m app.scripts.create_admin --email admin@example.com --password "Admin1234"
"""

import argparse
from datetime import UTC, datetime

from pydantic import TypeAdapter, ValidationError

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.common import Email, NewPassword


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="Admin")
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    try:
        email = TypeAdapter(Email).validate_python(args.email)
        password = TypeAdapter(NewPassword).validate_python(args.password)
    except ValidationError as exc:
        parser.error(exc.errors()[0]["msg"])

    with SessionLocal() as db:
        users = UserRepository(db)
        user = users.get_by_email(email)
        if user is None:
            password_hash = hash_password(password)
            user = users.add(User(name=args.name, email=email, password_hash=password_hash))
            action = "Created"
        else:
            action = "Promoted"
        user.role = UserRole.ADMIN
        user.email_verified_at = user.email_verified_at or datetime.now(UTC)
        db.commit()
        print(f"{action} admin {email}")  # noqa: T201


if __name__ == "__main__":
    main()
