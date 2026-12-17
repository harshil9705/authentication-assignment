from fastapi.testclient import TestClient
from sqlalchemy import update

from app.db.session import SessionLocal
from app.models import User, UserRole

API = "/api/v1"
PASSWORD = "Sup3rSecret"


def register(client: TestClient, email: str = "jane@example.com", name: str = "Jane Doe") -> dict:
    response = client.post(
        f"{API}/auth/register", json={"name": name, "email": email, "password": PASSWORD}
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str = "jane@example.com", password: str = PASSWORD):
    return client.post(f"{API}/auth/login", json={"email": email, "password": password})


def register_and_login(client: TestClient, email: str = "jane@example.com") -> dict:
    register(client, email=email)
    response = login(client, email=email)
    assert response.status_code == 200, response.text
    return response.json()


def bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def make_admin(email: str) -> None:
    with SessionLocal() as db:
        db.execute(update(User).where(User.email == email).values(role=UserRole.ADMIN))
        db.commit()
