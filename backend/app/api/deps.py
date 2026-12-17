from functools import lru_cache

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import EmailNotVerifiedError, NotAuthenticatedError, PermissionDeniedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User, UserRole
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.email_service import EmailSender, LoggingEmailSender
from app.services.login_rate_limiter import LoginRateLimiter
from app.services.user_service import UserService

_bearer = HTTPBearer(auto_error=False, description="JWT access token")


def get_email_sender() -> EmailSender:
    return LoggingEmailSender()


@lru_cache
def get_login_rate_limiter() -> LoginRateLimiter:
    settings = get_settings()
    return LoginRateLimiter(
        max_failed_per_email=settings.login_max_failed_per_email,
        max_failed_per_ip=settings.login_max_failed_per_ip,
        window_seconds=settings.login_attempt_window_minutes * 60,
    )


def get_auth_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    email_sender: EmailSender = Depends(get_email_sender),
    rate_limiter: LoginRateLimiter = Depends(get_login_rate_limiter),
) -> AuthService:
    return AuthService(db, settings, email_sender, rate_limiter)


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(db)


def get_client_ip(request: Request, settings: Settings = Depends(get_settings)) -> str:
    if settings.trust_forwarded_for:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise NotAuthenticatedError()
    user_id = decode_access_token(credentials.credentials)
    user = UserRepository(db).get_by_id(user_id) if user_id else None
    if user is None:
        raise NotAuthenticatedError("Your session is invalid or has expired.")
    return user


def require_verified_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_email_verified:
        raise EmailNotVerifiedError()
    return user


def require_admin(user: User = Depends(require_verified_user)) -> User:
    if user.role != UserRole.ADMIN:
        raise PermissionDeniedError()
    return user
