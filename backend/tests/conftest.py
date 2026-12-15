import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin-pass-123"
VIEWER = {"name": "Vera Viewer", "email": "vera@example.com", "password": "viewer-pass-123"}
JWT_SECRET = "test-secret-test-secret-test-secret-0123"


def make_settings(**overrides) -> Settings:
    values = {
        "database_url": "sqlite://",
        "seed_data": True,
        "jwt_secret": JWT_SECRET,
        "admin_email": ADMIN_EMAIL,
        "admin_password": ADMIN_PASSWORD,
    }
    return Settings(**{**values, **overrides})


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["accessToken"]


@pytest.fixture
def anon_client():
    """No credentials."""
    with TestClient(create_app(make_settings()), raise_server_exceptions=False) as c:
        yield c


@pytest.fixture
def client(anon_client):
    """Signed in as the bootstrap admin (can do everything)."""
    token = login(anon_client, ADMIN_EMAIL, ADMIN_PASSWORD)
    anon_client.headers["Authorization"] = f"Bearer {token}"
    return anon_client


@pytest.fixture
def viewer_client(anon_client):
    """Signed in as a self-registered viewer (read only)."""
    assert anon_client.post("/api/v1/auth/register", json=VIEWER).status_code == 201
    token = login(anon_client, VIEWER["email"], VIEWER["password"])
    anon_client.headers["Authorization"] = f"Bearer {token}"
    return anon_client


VALID = {"name": "Sam Lee", "role": "QA Engineer", "age": 29, "projects": ["Project Z"]}
