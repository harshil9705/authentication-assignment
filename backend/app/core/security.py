"""Password hashing, JWT access tokens and opaque one-time tokens."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings

_password_hasher = PasswordHasher()

# Verified against when the email is unknown so that login takes the same time
# whether or not the account exists (prevents user enumeration via timing).
_DUMMY_HASH = _password_hasher.hash("dummy-password-for-timing")

ACCESS_TOKEN_TYPE = "access"


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def simulate_password_verification(password: str) -> None:
    """Spend the same CPU time as a real check when no user matches the email."""
    verify_password(password, _DUMMY_HASH)


def create_access_token(user_id: uuid.UUID) -> tuple[str, int]:
    """Return a signed JWT and its lifetime in seconds."""
    settings = get_settings()
    lifetime = timedelta(minutes=settings.access_token_expire_minutes)
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": ACCESS_TOKEN_TYPE,
        "iat": now,
        "exp": now + lifetime,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, int(lifetime.total_seconds())


def decode_access_token(token: str) -> uuid.UUID | None:
    """Return the user id from a valid access token, or None if invalid/expired."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "type"]},
        )
        if payload["type"] != ACCESS_TOKEN_TYPE:
            return None
        return uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError):
        return None


def generate_opaque_token() -> str:
    """High-entropy random token for refresh / verification / reset links."""
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    """Only the SHA-256 of opaque tokens is stored, so a DB leak exposes no usable tokens.

    A fast hash is fine here (unlike passwords) because the input has ~384 bits of entropy.
    """
    return hashlib.sha256(token.encode()).hexdigest()
