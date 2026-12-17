"""Integration-test fixtures: a real PostgreSQL database migrated with Alembic.

The test database (TEST_DATABASE_URL) is created on first run and its tables are
truncated between tests, so every test starts from an empty schema.
"""

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parent.parent


class _TestEnv(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")
    test_database_url: str = "postgresql+psycopg://auth:auth@localhost:5432/auth_db_test"


TEST_DATABASE_URL = _TestEnv().test_database_url

# Must happen before the app is imported: settings and the engine are read at import time.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-for-hs256")
os.environ["TRUST_FORWARDED_FOR"] = "true"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.api.deps import get_email_sender, get_login_rate_limiter  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.login_rate_limiter import LoginRateLimiter  # noqa: E402


def _create_database_if_missing(url: str) -> None:
    target = make_url(url)
    admin_engine = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": target.database}
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{target.database}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session")
def migrated_database() -> Iterator[None]:
    _create_database_if_missing(TEST_DATABASE_URL)
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.attributes["database_url"] = TEST_DATABASE_URL
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield
    engine.dispose()


@pytest.fixture
def clean_database(migrated_database: None) -> Iterator[None]:
    """Integration tests start from empty tables (truncated afterwards)."""
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users, refresh_tokens, action_tokens CASCADE"))


@dataclass
class CapturingEmailSender:
    sent: list[dict[str, str]] = field(default_factory=list)

    def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append({"to": to, "subject": subject, "body": body})

    def last_token_for(self, email: str) -> str:
        message = next(m for m in reversed(self.sent) if m["to"] == email)
        match = re.search(r"token=([\w-]+)", message["body"])
        assert match, "no token link in email body"
        return match.group(1)


@pytest.fixture
def emails() -> CapturingEmailSender:
    return CapturingEmailSender()


@pytest.fixture
def client(clean_database: None, emails: CapturingEmailSender) -> Iterator[TestClient]:
    settings = get_settings()
    rate_limiter = LoginRateLimiter(
        max_failed_per_email=settings.login_max_failed_per_email,
        max_failed_per_ip=settings.login_max_failed_per_ip,
        window_seconds=settings.login_attempt_window_minutes * 60,
    )
    app.dependency_overrides[get_email_sender] = lambda: emails
    app.dependency_overrides[get_login_rate_limiter] = lambda: rate_limiter
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
