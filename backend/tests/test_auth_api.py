from datetime import UTC, datetime, timedelta

import jwt

from tests.conftest import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    JWT_SECRET,
    VALID,
    VIEWER,
    login,
)

AUTH = "/api/v1/auth"
EMPLOYEES = "/api/v1/employees"


def token_for(user_id: int, secret: str = JWT_SECRET, expires_in: timedelta | None = None) -> str:
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": now, "exp": now + (expires_in or timedelta(minutes=5))}
    return jwt.encode(payload, secret, algorithm="HS256")


# --- register ---------------------------------------------------------------


def test_register_creates_viewer_without_exposing_password(anon_client):
    r = anon_client.post(f"{AUTH}/register", json=VIEWER)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == VIEWER["email"] and body["role"] == "viewer"
    assert set(body) == {"id", "name", "email", "role"}


def test_register_ignores_a_requested_role(anon_client):
    r = anon_client.post(f"{AUTH}/register", json={**VIEWER, "role": "admin"})
    assert r.status_code == 201
    assert r.json()["role"] == "viewer"


def test_register_duplicate_email_is_409_case_insensitive(anon_client):
    assert anon_client.post(f"{AUTH}/register", json=VIEWER).status_code == 201
    r = anon_client.post(f"{AUTH}/register", json={**VIEWER, "email": VIEWER["email"].upper()})
    assert r.status_code == 409
    assert r.headers["content-type"].startswith("application/problem+json")


def test_register_validates_input(anon_client):
    r = anon_client.post(
        f"{AUTH}/register", json={"name": "", "email": "nope", "password": "short"}
    )
    assert r.status_code == 400
    assert set(r.json()["errors"]) == {"name", "email", "password"}


# --- login / me -------------------------------------------------------------


def test_login_returns_token_and_user(anon_client):
    r = anon_client.post(f"{AUTH}/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    body = r.json()
    assert body["tokenType"] == "bearer" and body["expiresIn"] == 3600
    assert body["user"]["role"] == "admin"
    assert body["accessToken"]


def test_login_email_is_case_insensitive(anon_client):
    r = anon_client.post(
        f"{AUTH}/login", json={"email": ADMIN_EMAIL.upper(), "password": ADMIN_PASSWORD}
    )
    assert r.status_code == 200


def test_login_failures_look_identical_for_wrong_password_and_unknown_user(anon_client):
    wrong = anon_client.post(f"{AUTH}/login", json={"email": ADMIN_EMAIL, "password": "nope-nope"})
    unknown = anon_client.post(f"{AUTH}/login", json={"email": "who@example.com", "password": "x"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert wrong.headers["www-authenticate"] == "Bearer"


def test_me_returns_current_user(client):
    r = client.get(f"{AUTH}/me")
    assert r.status_code == 200 and r.json()["email"] == ADMIN_EMAIL


def test_me_requires_a_token(anon_client):
    assert anon_client.get(f"{AUTH}/me").status_code == 401


# --- authentication on protected routes -------------------------------------


def test_employees_require_a_token(anon_client):
    r = anon_client.get(EMPLOYEES)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"
    assert r.headers["content-type"].startswith("application/problem+json")


def test_garbage_token_is_401(anon_client):
    r = anon_client.get(EMPLOYEES, headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401


def test_non_bearer_scheme_is_401(anon_client):
    r = anon_client.get(EMPLOYEES, headers={"Authorization": "Basic YWRtaW46cGFzcw=="})
    assert r.status_code == 401


def test_expired_token_is_401(anon_client):
    expired = token_for(1, expires_in=timedelta(minutes=-5))
    assert (
        anon_client.get(EMPLOYEES, headers={"Authorization": f"Bearer {expired}"}).status_code
        == 401
    )


def test_token_signed_with_another_secret_is_401(anon_client):
    forged = token_for(1, secret="another-secret-another-secret-0123456789")
    assert (
        anon_client.get(EMPLOYEES, headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    )


def test_token_for_deleted_or_unknown_user_is_401(anon_client):
    ghost = token_for(9999)
    assert (
        anon_client.get(EMPLOYEES, headers={"Authorization": f"Bearer {ghost}"}).status_code == 401
    )


# --- authorization (roles) --------------------------------------------------


def test_viewer_can_read(viewer_client):
    assert viewer_client.get(EMPLOYEES).status_code == 200
    assert viewer_client.get(f"{EMPLOYEES}/1").status_code == 200


def test_viewer_cannot_write(viewer_client):
    for r in (
        viewer_client.post(EMPLOYEES, json=VALID),
        viewer_client.put(f"{EMPLOYEES}/1", json=VALID),
        viewer_client.delete(f"{EMPLOYEES}/1"),
    ):
        assert r.status_code == 403
        assert r.headers["content-type"].startswith("application/problem+json")
    # nothing changed
    assert viewer_client.get(f"{EMPLOYEES}/1").json()["name"] == "John Doe"


def test_admin_can_write(client):
    assert client.post(EMPLOYEES, json=VALID).status_code == 201
    assert client.put(f"{EMPLOYEES}/1", json=VALID).status_code == 200
    assert client.delete(f"{EMPLOYEES}/2").status_code == 204


def test_login_helper_roundtrip(anon_client):
    assert login(anon_client, ADMIN_EMAIL, ADMIN_PASSWORD)
