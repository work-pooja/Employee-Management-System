import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def client():
    settings = Settings(database_url="sqlite://", seed_data=True)
    with TestClient(create_app(settings), raise_server_exceptions=False) as c:
        yield c


VALID = {"name": "Sam Lee", "role": "QA Engineer", "age": 29, "projects": ["Project Z"]}
