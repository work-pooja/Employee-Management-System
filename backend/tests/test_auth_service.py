import pytest

from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService

SECRET = "unit-test-secret-unit-test-secret-0123"


class FakeUserRepository:
    def __init__(self):
        self.items = {}

    def get(self, user_id):
        return self.items.get(user_id)

    def get_by_email(self, email):
        return next((u for u in self.items.values() if u.email == email), None)

    def add(self, user):
        user.id = len(self.items) + 1
        self.items[user.id] = user
        return user


@pytest.fixture
def service():
    return AuthService(FakeUserRepository(), SECRET, 60)


DATA = RegisterRequest(name="Sam", email="Sam@Example.com", password="long-enough-pw")


def test_hash_is_not_plaintext_and_verifies():
    hashed = hash_password("hunter2hunter2")
    assert "hunter2" not in hashed
    assert verify_password(hashed, "hunter2hunter2")
    assert not verify_password(hashed, "wrong")
    assert not verify_password("not-a-hash", "anything")


def test_token_roundtrip_and_rejections():
    token = create_access_token(7, SECRET, 5)
    assert decode_access_token(token, SECRET) == 7
    assert decode_access_token(token, "other-secret-other-secret-0123456789") is None
    assert decode_access_token(token + "x", SECRET) is None
    assert decode_access_token(create_access_token(7, SECRET, -1), SECRET) is None


def test_register_normalizes_email_hashes_password_and_sets_viewer(service):
    user = service.register(DATA)
    assert user.email == "sam@example.com"
    assert user.role == "viewer"
    assert user.password_hash != DATA.password


def test_register_duplicate_raises_conflict(service):
    service.register(DATA)
    with pytest.raises(ConflictError):
        service.register(DATA)


def test_login_success_returns_token_for_user(service):
    user = service.register(DATA)
    logged_in, token = service.login("SAM@example.com", DATA.password)
    assert logged_in.id == user.id
    assert service.user_from_token(token).id == user.id


def test_login_wrong_password_and_unknown_user_raise_same_error(service):
    service.register(DATA)
    with pytest.raises(UnauthorizedError) as wrong:
        service.login("sam@example.com", "bad-password")
    with pytest.raises(UnauthorizedError) as unknown:
        service.login("nobody@example.com", "bad-password")
    assert wrong.value.detail == unknown.value.detail


def test_user_from_token_rejects_bad_tokens(service):
    with pytest.raises(UnauthorizedError):
        service.user_from_token("garbage")
    ghost = create_access_token(99, SECRET, 5)
    with pytest.raises(UnauthorizedError):
        service.user_from_token(ghost)
