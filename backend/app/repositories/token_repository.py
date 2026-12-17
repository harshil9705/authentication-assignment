import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import ActionToken, ActionTokenPurpose, RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, token: RefreshToken) -> None:
        self.db.add(token)

    def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        # Row lock so two concurrent refreshes with the same token cannot both rotate it.
        return self.db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
        )

    def revoke_all_for_user(self, user_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )


class ActionTokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, token: ActionToken) -> None:
        self.db.add(token)

    def get_by_hash_for_update(
        self, token_hash: str, purpose: ActionTokenPurpose
    ) -> ActionToken | None:
        return self.db.scalar(
            select(ActionToken)
            .where(ActionToken.token_hash == token_hash, ActionToken.purpose == purpose)
            .with_for_update()
        )

    def invalidate_unused_for_user(
        self, user_id: uuid.UUID, purpose: ActionTokenPurpose, now: datetime
    ) -> None:
        """Ensure only the most recently issued link of a given purpose works."""
        self.db.execute(
            update(ActionToken)
            .where(
                ActionToken.user_id == user_id,
                ActionToken.purpose == purpose,
                ActionToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
