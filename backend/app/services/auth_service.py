from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import Settings
from app.core.errors import (
    EmailAlreadyRegisteredError,
    EmailAlreadyVerifiedError,
    InvalidCredentialsError,
    InvalidOrExpiredTokenError,
    InvalidRefreshTokenError,
)
from app.models import ActionToken, ActionTokenPurpose, RefreshToken, User
from app.repositories.token_repository import ActionTokenRepository, RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.services.email_service import EmailSender
from app.services.login_rate_limiter import LoginRateLimiter


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int


class AuthService:
    def __init__(
        self,
        db: Session,
        settings: Settings,
        email_sender: EmailSender,
        rate_limiter: LoginRateLimiter,
    ) -> None:
        self.db = db
        self.settings = settings
        self.email_sender = email_sender
        self.rate_limiter = rate_limiter
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)
        self.action_tokens = ActionTokenRepository(db)

    # --- Registration & login -------------------------------------------------

    def register(self, name: str, email: str, password: str) -> User:
        if self.users.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError()
        user = User(name=name, email=email, password_hash=security.hash_password(password))
        try:
            self.users.add(user)
        except IntegrityError as exc:  # lost a race with a concurrent registration
            self.db.rollback()
            raise EmailAlreadyRegisteredError() from exc
        self._send_verification_email(user)
        self.db.commit()
        return user

    def login(self, email: str, password: str, client_ip: str) -> TokenPair:
        self.rate_limiter.ensure_allowed(email, client_ip)

        user = self.users.get_by_email(email)
        if user is None:
            security.simulate_password_verification(password)
        if user is None or not security.verify_password(password, user.password_hash):
            self.rate_limiter.record_failure(email, client_ip)
            raise InvalidCredentialsError()

        self.rate_limiter.reset(email)
        tokens = self._issue_tokens(user)
        self.db.commit()
        return tokens

    # --- Sessions ---------------------------------------------------------------

    def refresh(self, raw_refresh_token: str) -> TokenPair:
        """Rotate the refresh token: the presented one is revoked and a new pair issued."""
        now = _utcnow()
        record = self.refresh_tokens.get_by_hash_for_update(security.hash_token(raw_refresh_token))
        if record is None or record.expires_at <= now:
            raise InvalidRefreshTokenError()

        if record.revoked_at is not None:
            # A revoked token being replayed means it may have been stolen; end every
            # session for this user so the attacker's rotated token stops working too.
            self.refresh_tokens.revoke_all_for_user(record.user_id, now)
            self.db.commit()
            raise InvalidRefreshTokenError()

        user = self.users.get_by_id(record.user_id)
        if user is None:
            raise InvalidRefreshTokenError()

        record.revoked_at = now
        tokens = self._issue_tokens(user)
        self.db.commit()
        return tokens

    def logout(self, raw_refresh_token: str) -> None:
        """Idempotent: an unknown or already-revoked token is not an error."""
        record = self.refresh_tokens.get_by_hash_for_update(security.hash_token(raw_refresh_token))
        if record is not None and record.revoked_at is None:
            record.revoked_at = _utcnow()
        self.db.commit()

    # --- Email verification -------------------------------------------------------

    def verify_email(self, raw_token: str) -> None:
        token = self._consume_action_token(raw_token, ActionTokenPurpose.EMAIL_VERIFICATION)
        user = self.users.get_by_id(token.user_id)
        if user is not None and not user.is_email_verified:
            user.email_verified_at = _utcnow()
        self.db.commit()

    def resend_verification_email(self, user: User) -> None:
        if user.is_email_verified:
            raise EmailAlreadyVerifiedError()
        self._send_verification_email(user)
        self.db.commit()

    # --- Password reset -------------------------------------------------------------

    def request_password_reset(self, email: str) -> None:
        """Always succeeds silently so the endpoint cannot be used to discover accounts."""
        user = self.users.get_by_email(email)
        if user is None:
            return
        raw_token = self._create_action_token(
            user,
            ActionTokenPurpose.PASSWORD_RESET,
            timedelta(minutes=self.settings.password_reset_expire_minutes),
        )
        link = f"{self.settings.frontend_url}/reset-password?token={raw_token}"
        self.email_sender.send(
            to=user.email,
            subject="Reset your password",
            body=f"Hi {user.name},\n\nReset your password using this link "
            f"(valid for {self.settings.password_reset_expire_minutes} minutes):\n{link}\n\n"
            "If you did not request this, you can ignore this email.",
        )
        self.db.commit()

    def reset_password(self, raw_token: str, new_password: str) -> None:
        token = self._consume_action_token(raw_token, ActionTokenPurpose.PASSWORD_RESET)
        user = self.users.get_by_id(token.user_id)
        if user is None:
            raise InvalidOrExpiredTokenError()
        now = _utcnow()
        user.password_hash = security.hash_password(new_password)
        # Receiving the reset link proves control of the inbox.
        if not user.is_email_verified:
            user.email_verified_at = now
        # Whoever knew the old password must not keep a live session.
        self.refresh_tokens.revoke_all_for_user(user.id, now)
        self.db.commit()

    # --- Helpers -----------------------------------------------------------------------

    def _issue_tokens(self, user: User) -> TokenPair:
        access_token, expires_in = security.create_access_token(user.id)
        raw_refresh = security.generate_opaque_token()
        self.refresh_tokens.add(
            RefreshToken(
                user_id=user.id,
                token_hash=security.hash_token(raw_refresh),
                expires_at=_utcnow() + timedelta(days=self.settings.refresh_token_expire_days),
            )
        )
        return TokenPair(access_token, raw_refresh, expires_in)

    def _send_verification_email(self, user: User) -> None:
        raw_token = self._create_action_token(
            user,
            ActionTokenPurpose.EMAIL_VERIFICATION,
            timedelta(hours=self.settings.email_verification_expire_hours),
        )
        link = f"{self.settings.frontend_url}/verify-email?token={raw_token}"
        self.email_sender.send(
            to=user.email,
            subject="Verify your email address",
            body=f"Hi {user.name},\n\nConfirm your email address using this link:\n{link}",
        )

    def _create_action_token(
        self, user: User, purpose: ActionTokenPurpose, lifetime: timedelta
    ) -> str:
        now = _utcnow()
        self.action_tokens.invalidate_unused_for_user(user.id, purpose, now)
        raw_token = security.generate_opaque_token()
        self.action_tokens.add(
            ActionToken(
                user_id=user.id,
                purpose=purpose,
                token_hash=security.hash_token(raw_token),
                expires_at=now + lifetime,
            )
        )
        return raw_token

    def _consume_action_token(self, raw_token: str, purpose: ActionTokenPurpose) -> ActionToken:
        now = _utcnow()
        token = self.action_tokens.get_by_hash_for_update(security.hash_token(raw_token), purpose)
        if token is None or token.used_at is not None or token.expires_at <= now:
            raise InvalidOrExpiredTokenError()
        token.used_at = now
        return token


def _utcnow() -> datetime:
    return datetime.now(UTC)
