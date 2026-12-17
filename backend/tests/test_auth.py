from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models import User
from tests.helpers import API, PASSWORD, bearer, login, register, register_and_login


class TestRegistration:
    def test_creates_user_with_hashed_password(self, client):
        body = register(client, email="Jane@Example.com")

        assert body["email"] == "jane@example.com"
        assert body["email_verified"] is False
        assert "password" not in body and "password_hash" not in body
        with SessionLocal() as db:
            stored = db.scalar(select(User).where(User.email == "jane@example.com"))
        assert stored.password_hash != PASSWORD
        assert stored.password_hash.startswith("$argon2")

    def test_duplicate_email_is_rejected_case_insensitively(self, client):
        register(client, email="jane@example.com")

        response = client.post(
            f"{API}/auth/register",
            json={"name": "Other", "email": "JANE@example.com", "password": PASSWORD},
        )

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"

    def test_invalid_input_returns_field_level_errors(self, client):
        response = client.post(
            f"{API}/auth/register",
            json={"name": "", "email": "not-an-email", "password": "short"},
        )

        assert response.status_code == 422
        error = response.json()["error"]
        assert error["code"] == "VALIDATION_ERROR"
        assert {d["field"] for d in error["details"]} == {"name", "email", "password"}


class TestLogin:
    def test_returns_token_pair_usable_on_protected_route(self, client):
        register(client)

        response = login(client)

        assert response.status_code == 200
        tokens = response.json()
        assert tokens["token_type"] == "bearer"
        assert tokens["expires_in"] == 15 * 60
        me = client.get(f"{API}/users/me", headers=bearer(tokens["access_token"]))
        assert me.status_code == 200
        assert me.json()["email"] == "jane@example.com"

    def test_wrong_password_and_unknown_email_give_identical_errors(self, client):
        register(client)

        wrong_password = login(client, password="Wrong-pass1")
        unknown_email = login(client, email="nobody@example.com")

        assert wrong_password.status_code == unknown_email.status_code == 401
        assert wrong_password.json() == unknown_email.json()
        assert wrong_password.json()["error"]["message"] == "Invalid email or password."

    def test_locks_out_email_after_repeated_failures(self, client):
        register(client)
        max_failures = get_settings().login_max_failed_per_email
        for _ in range(max_failures):
            assert login(client, password="Wrong-pass1").status_code == 401

        # Even the correct password is refused while the lockout is active.
        response = login(client)

        assert response.status_code == 429
        assert response.json()["error"]["code"] == "TOO_MANY_ATTEMPTS"
        assert int(response.headers["Retry-After"]) > 0


class TestProtectedRoutes:
    def test_missing_token_is_rejected(self, client):
        response = client.get(f"{API}/users/me")

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"

    def test_expired_access_token_is_rejected(self, client):
        tokens = register_and_login(client)
        settings = get_settings()
        sub = jwt.decode(tokens["access_token"], options={"verify_signature": False})["sub"]
        expired = jwt.encode(
            {"sub": sub, "type": "access", "exp": datetime.now(UTC) - timedelta(seconds=1)},
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )

        response = client.get(f"{API}/users/me", headers=bearer(expired))

        assert response.status_code == 401

    def test_token_signed_with_another_key_is_rejected(self, client):
        tokens = register_and_login(client)
        sub = jwt.decode(tokens["access_token"], options={"verify_signature": False})["sub"]
        forged = jwt.encode(
            {"sub": sub, "type": "access", "exp": datetime.now(UTC) + timedelta(minutes=5)},
            "attacker-controlled-secret-key-of-sufficient-length",
            algorithm="HS256",
        )

        response = client.get(f"{API}/users/me", headers=bearer(forged))

        assert response.status_code == 401
