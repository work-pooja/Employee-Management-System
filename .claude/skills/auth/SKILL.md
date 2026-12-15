---
name: auth
description: Use when adding, changing, or reviewing authentication (who is calling) or authorization (what they may do) in this project, on the FastAPI backend or the Angular app. Covers basic security rules, HTTP Basic auth (Base64 username:password in the Authorization header, HTTPS only), role checks, error responses, Angular handling, and tests.
---

# Authentication and authorization

Builds on the `backend-api` skill (layers, `/api/v1` versioning, RFC 7807 errors) and the `git-workflow` skill (branch, commit, PR).

- **Authentication (authn)**: proves who the caller is. Failure is `401 Unauthorized`.
- **Authorization (authz)**: decides what that caller may do. Failure is `403 Forbidden`.

Keep them separate: one dependency authenticates and returns the user, another checks the role or ownership.

## 0. What this project does today

Real user accounts use **email + password sign-up/sign-in and a short-lived JWT bearer token** (not Basic auth). See `backend/README.md` ("Authentication and roles").

- Backend: `app/core/security.py` (Argon2id + JWT), `app/services/auth_service.py`, `app/api/deps.py` (`current_user`, `require_role`), `app/api/v1/auth.py`. The `/api/v1` router requires a signed-in user; `/auth/register` and `/auth/login` are the only public routes. Writes on employees need the `admin` role. Self sign-up always creates `viewer`; admins come from `EMS_ADMIN_EMAIL` / `EMS_ADMIN_PASSWORD`.
- Angular: `src/store/auth-store.ts` (session), `auth.interceptor.ts` (adds the token to `/api/v1/*` only, signs out on 401), `auth.guard.ts` (route guards, UX only), pages `app/sign-in` and `app/sign-up`. The token (never the password) is kept in `sessionStorage` so a refresh keeps you signed in.
- New protected endpoints just go under the `/api/v1` router; add `dependencies=[Depends(require_role(...))]` where only some roles may call them. Tests use the `client` (admin), `viewer_client` and `anon_client` fixtures in `backend/tests/conftest.py`.
- Basic auth (section 2) stays the guidance for dev, internal tools and service-to-service calls, if one is ever needed.

## 1. Basic rules (mandatory)

1. **Enforce on the server.** Angular route guards and hidden buttons are UX only; every protected endpoint must check on the backend.
2. **Deny by default.** Protect the whole `/api/v1` router with a dependency, then open specific routes explicitly (for example a health check). A new endpoint must never be public by accident.
3. **HTTPS everywhere** outside `localhost`. Credentials and tokens must never travel over plain HTTP (see section 2).
4. **Never store plaintext passwords.** Hash with Argon2id (`argon2-cffi`) or bcrypt. Never use MD5, SHA-1, or plain SHA-256 for passwords, and never invent your own crypto.
5. **No secrets in the repo.** Passwords, keys and tokens come from `EMS_*` environment variables or an uncommitted `.env` (see `backend/app/core/config.py`). Do not commit real or test credentials, and do not put them in README examples.
6. **Constant-time comparison** for secrets (`secrets.compare_digest`, or the hasher's `verify`). Run the hash check even when the username does not exist (dummy hash) so response time does not reveal valid usernames.
7. **Generic failure messages.** "Invalid credentials" for both unknown user and wrong password. Do not say which one failed.
8. **Never log** passwords, `Authorization` headers, tokens, or request bodies that contain them.
9. **Least privilege.** Give each role only what it needs; default new users to the lowest role.
10. **Check ownership as well as role** when a resource belongs to someone (object-level authorization), not only "is the user an admin".
11. **Rate-limit or lock out** repeated failed logins before this is exposed beyond a trusted network.
12. **CORS is not authentication.** Keep the allowed origins list narrow (`http://localhost:4200` in dev). Do not use `*` with credentials.
13. **Never put credentials in URLs** (`https://user:pass@host`, `?token=`). They leak into logs and browser history.

## 2. HTTP Basic authentication

**What it is:** the client sends `Authorization: Basic <base64(username:password)>` on every request.

```
Authorization: Basic YWRtaW46czNjcmV0      # base64("admin:s3cret")
```

**Safety rules**

- Base64 is encoding, not encryption. Anyone who sees the header can read the password, so Basic auth is **only acceptable over HTTPS**. Behind a TLS-terminating proxy in production, enforce HTTPS (redirect HTTP, add HSTS). Plain HTTP is allowed only on `localhost` for development.
- The password is sent on every request, so a leak exposes the real credential, not a short-lived token. Use it for dev, internal tools, and service-to-service calls.
- For the real Angular app with user logins, prefer short-lived tokens (OAuth2 password flow or JWT bearer tokens) instead. If we adopt them, write that in its own PR and update this skill.
- The browser caches Basic credentials and offers no real logout. Another reason not to use it for end-user sessions.
- Unauthenticated responses must be `401` with `WWW-Authenticate: Basic realm="ems"` (without it, clients do not know which scheme to use).

**FastAPI implementation** (a sketch; the core flow was checked with an in-memory user dict, the repository wiring was not. Put the dependency in `app/api/deps.py`, the lookup in the user repository, the check in a service):

```python
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

hasher = PasswordHasher()                      # Argon2id
DUMMY_HASH = hasher.hash("not-a-real-password")  # used when the user does not exist
basic = HTTPBasic(realm="ems")


def current_user(creds: Annotated[HTTPBasicCredentials, Depends(basic)], users=Depends(get_user_repo)):
    user = users.get_by_username(creds.username)          # None if unknown
    try:
        ok = hasher.verify(user.password_hash if user else DUMMY_HASH, creds.password)
    except (VerifyMismatchError, InvalidHashError):
        ok = False
    if not (user and ok):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid credentials",
            headers={"WWW-Authenticate": 'Basic realm="ems"'},
        )
    return user
```

- `HTTPBasic` already decodes the Base64 header; never decode it by hand. With `auto_error` left at its default, a missing header gives `401` plus `WWW-Authenticate`.
- Store users (username, `password_hash`, `role`) in the database. For a quick dev-only setup, read one admin user from `EMS_ADMIN_USER` and `EMS_ADMIN_PASSWORD_HASH`; never hard-code a password.
- Errors must stay RFC 7807 `application/problem+json` like the rest of the API. `AppError` in `app/core/errors.py` does not carry headers yet, so add `UnauthorizedError` and `ForbiddenError` there, with support for the `WWW-Authenticate` header, instead of hand-rolling responses per route.
- Add `argon2-cffi` to `backend/requirements.txt`.

**Applying it to the API**

```python
# app/api/v1/__init__.py — protect everything under /api/v1 by default
router = APIRouter(prefix="/api/v1", dependencies=[Depends(current_user)])
```

Public routes (for example `/health`) go on a separate router that is not under this dependency.

## 3. Authorization (roles)

Start with simple roles: `admin` (full access) and `viewer` (read only). Roles live on the user record, not in the client.

```python
def require_role(*roles: str):
    def check(user=Depends(current_user)):
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user
    return check

@router.delete("/{employee_id}", status_code=204, dependencies=[Depends(require_role("admin"))])
def delete_employee(...): ...
```

Suggested policy for `/api/v1/employees`: `GET` for any authenticated user; `POST`, `PUT`, `DELETE` for `admin`.

- `401` = not authenticated (missing or bad credentials). `403` = authenticated but not allowed. Do not mix them up.
- Business rules about ownership belong in the service layer (it receives the user), not in the router.
- Use `404` instead of `403` when revealing that a resource exists would itself leak information.

## 4. Angular side

- Only send credentials to our own API origin. Add an `HttpInterceptor` that sets the `Authorization` header for `/api/` requests and nothing else.
- Keep credentials in memory (a signal in an auth service). Never store passwords in `localStorage`, `sessionStorage`, or cookies, and do not write them to the console. With token auth, the short-lived access token may be kept in `sessionStorage` (cleared when the tab closes), which is what `auth-store.ts` does; anything in web storage is readable by injected scripts, so keep tokens short-lived and avoid `innerHTML` with untrusted data.
- Handle `401` (show the login form, clear the stored credentials) and `403` (show "not allowed") in the interceptor or in `apiErrorMessage` in `src/store/employee-api.ts`.
- Route guards (`canActivate`) may hide pages for a better UX, but they are not security. The backend decides.
- The dev proxy (`proxy.conf.json`) forwards `/api` to `http://localhost:8000`, so the dev flow stays same-origin and needs no CORS changes.

## 5. Tests (required with any auth change)

Use the `TestClient` in `backend/tests/` (the `auth=(user, password)` argument sends Basic auth). At minimum:

| Case | Expect |
|---|---|
| No `Authorization` header | 401 and a `WWW-Authenticate: Basic` header |
| Wrong password | 401 |
| Unknown user | 401, same body as wrong password |
| Valid user, role not allowed | 403 |
| Valid user, role allowed | success status |
| Public route (for example `/health`) without auth | 200 |

Also add a unit test for the service-level rules and for password hashing and verification. Existing API tests need to send valid credentials (or override the `current_user` dependency in the test fixture).

## 6. Before opening the PR

1. No secrets, real passwords or tokens in the diff (`git diff main | grep -i -E "password|secret|token"`).
2. Every new route is covered by the router dependency or a `require_role` check.
3. Passwords only ever appear hashed; nothing sensitive is logged.
4. `backend/README.md` documents the auth scheme, the roles, and the required `EMS_*` variables.
5. Run the checks from the `backend-api` skill (`ruff check`, `ruff format --check`, `pytest`). Then `curl` one protected endpoint: without credentials, with wrong credentials, with valid credentials (`curl -u user:pass https://...`). Put the results in the PR's Testing section.
