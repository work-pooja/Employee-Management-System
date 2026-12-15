# Employee Management API

FastAPI (Python 3.11+) backend for the Angular app. URL-versioned (`/api/v1/*`) and layered per the `backend-api` skill.

## Layout
`app/api` (routers) -> `app/services` (business rules) -> `app/repositories` (SQLAlchemy) -> `app/models` (entities). Request/response schemas are in `app/schemas`. Tests are in `tests/`.

## Setup and run
```
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```
The API is at http://localhost:8000. Swagger UI: `/docs`; OpenAPI schema: `/openapi.json`.

A SQLite database (`employees.db`, git-ignored) is created on startup and seeded with 3 employees when empty. The Angular dev server proxies `/api` to port 8000 (`proxy.conf.json`).

## Configuration
Environment variables (or an uncommitted `backend/.env`):

| Variable | Default |
|---|---|
| `EMS_DATABASE_URL` | `sqlite:///./employees.db` |
| `EMS_CORS_ORIGINS` | `["http://localhost:4200"]` (JSON list) |
| `EMS_SEED_DATA` | `true` |
| `EMS_JWT_SECRET` | random per process (tokens stop working after a restart). **Set a long random value in any shared environment.** |
| `EMS_ACCESS_TOKEN_MINUTES` | `60` |
| `EMS_ADMIN_EMAIL` / `EMS_ADMIN_PASSWORD` | unset. If both are set, an admin account is created at startup (if that email does not exist yet). |

## Authentication and roles
Users sign up and sign in with email and password; the API returns a short-lived JWT used as `Authorization: Bearer <token>`. Passwords are stored as Argon2id hashes. Everything under `/api/v1` except `/auth/register` and `/auth/login` requires a valid token (deny by default). Use HTTPS outside localhost.

| Role | Can do |
|---|---|
| `viewer` (default for sign-up) | read employees |
| `admin` | read, create, update, delete employees |

Self sign-up can only create `viewer` accounts. To get an admin, start the server with `EMS_ADMIN_EMAIL` and `EMS_ADMIN_PASSWORD` set:
```
EMS_ADMIN_EMAIL=you@example.com EMS_ADMIN_PASSWORD='choose-a-long-password' \
  .venv/bin/uvicorn app.main:app --reload --port 8000
```
Auth errors are RFC 7807: `401` (missing/invalid/expired token, bad login; with `WWW-Authenticate: Bearer`) and `403` (signed in but not allowed). Not built yet: login rate limiting or lockout, password reset, refresh tokens. Add rate limiting before exposing the API beyond a trusted network.

## Endpoints (v1)
| Method | Path | Success | Errors |
|---|---|---|---|
| POST | `/api/v1/auth/register` `{ name, email, password }` | 201 user (role `viewer`) | 400 (password 8-128 chars), 409 email taken |
| POST | `/api/v1/auth/login` `{ email, password }` | 200 `{ accessToken, tokenType, expiresIn, user }` | 401 |
| GET | `/api/v1/auth/me` | 200 user | 401 |
| GET | `/api/v1/employees?page=1&pageSize=20` | 200 `{ data: [...], meta: { page, pageSize, total } }` | 400 invalid paging (`pageSize` max 100), 401 |
| GET | `/api/v1/employees/{id}` | 200 employee | 401, 404 |
| POST | `/api/v1/employees` (admin) | 201 employee + `Location` | 400, 401, 403 |
| PUT | `/api/v1/employees/{id}` (admin) | 200 employee | 400, 401, 403, 404 |
| DELETE | `/api/v1/employees/{id}` (admin) | 204 | 401, 403, 404 |

Employee JSON: `{ "id": 1, "name": "...", "role": "...", "age": 30, "projects": ["..."] }`. Request bodies omit `id` (assigned by the database): `name` and `role` required (max 100), `age` 16-100, `projects` at least one non-empty item. Errors are RFC 7807 `application/problem+json`; validation errors include `errors: { field: [messages] }`. Unversioned paths (`/api/employees`) return 404.

## Checks
```
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest
```
