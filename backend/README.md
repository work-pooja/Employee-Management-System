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

## Endpoints (v1)
| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/api/v1/employees?page=1&pageSize=20` | 200 `{ data: [...], meta: { page, pageSize, total } }` | 400 invalid paging (`pageSize` max 100) |
| GET | `/api/v1/employees/{id}` | 200 employee | 404 |
| POST | `/api/v1/employees` | 201 employee + `Location` | 400 |
| PUT | `/api/v1/employees/{id}` | 200 employee | 400, 404 |
| DELETE | `/api/v1/employees/{id}` | 204 | 404 |

Employee JSON: `{ "id": 1, "name": "...", "role": "...", "age": 30, "projects": ["..."] }`. Request bodies omit `id` (assigned by the database): `name` and `role` required (max 100), `age` 16-100, `projects` at least one non-empty item. Errors are RFC 7807 `application/problem+json`; validation errors include `errors: { field: [messages] }`. Unversioned paths (`/api/employees`) return 404.

## Checks
```
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest
```
