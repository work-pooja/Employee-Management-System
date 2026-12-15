---
name: backend-api
description: Use when creating, changing, or reviewing backend REST API endpoints (FastAPI / Python) for this project. Enforces URL versioning (/api/v1/*) and a layered layout (api routers -> services -> repositories -> models), with Pydantic validation, RFC 7807 errors, and tests per layer.
---

# Backend API (FastAPI / Python)

Builds on the `git-workflow` skill for branch, commit and PR steps.

The backend lives in the top-level `backend/` folder (separate from `src/`, the Angular app). It is a FastAPI app on Python 3.11+ with SQLAlchemy 2 for data access, Pydantic v2 for schemas, and pytest for tests. The .NET API that used to live in `api/` has been removed; do not recreate it.

## 1. Versioned URLs (mandatory)

Every endpoint lives under `/api/v<major>/`. No unversioned routes.

```
GET    /api/v1/employees
GET    /api/v1/employees/{id}
POST   /api/v1/employees
PUT    /api/v1/employees/{id}
DELETE /api/v1/employees/{id}
```

The version is a router prefix, one package per version:

```python
# app/api/v1/__init__.py
router = APIRouter(prefix="/api/v1")
router.include_router(employees.router)

# app/main.py
app.include_router(v1_router)   # nothing is mounted at /api, so unversioned calls 404
```

- Plural, lowercase resource names; no verbs in paths.
- Add `app/api/v2/` with its own `APIRouter(prefix="/api/v2")` only for breaking changes (removed/renamed fields, changed semantics). Additive changes stay in the current version.
- Keep the old version working until the Angular app has moved off it; mark its routes `deprecated=True` when the replacement ships.

## 2. Layered layout

```
backend/
  requirements.txt            # runtime deps
  requirements-dev.txt        # + pytest, httpx, ruff
  pyproject.toml              # pytest + ruff config
  app/
    main.py                   # create_app(): CORS, error handlers, routers, lifespan
    api/
      deps.py                 # dependency providers (session, services)
      v1/                     # presentation: HTTP only
        __init__.py           # /api/v1 router
        employees.py
    schemas/employee.py       # Pydantic request/response models + validation
    services/employee_service.py        # business rules
    repositories/employee_repository.py # queries and persistence
    models/employee.py        # SQLAlchemy entities
    core/                     # config (env), database, errors (RFC 7807)
    seed.py                   # dev seed data
  tests/
    conftest.py               # TestClient on in-memory SQLite
    test_employee_service.py  # unit: service with a fake repository
    test_employees_api.py     # integration: real routes via TestClient
```

Dependencies point one way: `api -> services -> repositories -> models`. A lower layer never imports a higher one. Wire layers with FastAPI `Depends` providers in `api/deps.py`.

| Layer | Does | Must not |
|---|---|---|
| api (routers) | bind and validate schemas, call one service method, return the right status | contain business rules, touch the `Session` or models directly |
| services | business rules, orchestration, raise `AppError` subclasses | know about HTTP (`Request`, `Response`, status codes) |
| repositories | queries and commits via SQLAlchemy | contain business rules |
| models | table definitions | import anything from other layers |

## 3. Adding an endpoint (checklist)

1. Model change in `app/models/`. There are no migrations yet (tables are created at startup); if the change alters an existing table, call it out in the PR, or introduce Alembic in its own PR first.
2. Repository method in `repositories/`.
3. Service method in `services/`.
4. Request/response schemas in `schemas/` (never return ORM models from routes; set `response_model`).
5. Route in `app/api/v1/<resource>.py` with `response_model`, `status_code`, and `responses={...}` for error codes.
6. Register new routers in `app/api/v1/__init__.py`; new providers in `api/deps.py`.
7. Tests: unit test for the service, integration test for the route (happy path plus at least one error case).
8. Document the endpoint (method, path, request, responses) in `backend/README.md`.

## 4. Conventions

- Match the frontend's `Employee` shape (`id`, `name`, `role`, `age`, `projects[]`) unless the task changes it; JSON is camelCase on the wire (`pageSize`). If the shape changes, update the Angular interface in `src/store/employee-api.ts` in the same PR or note the follow-up.
- Status codes: `200` read/update, `201` create (set a `Location` header), `204` delete, `400` validation error, `404` not found, `409` conflict, `500` unexpected. Validation failures are `400`, not FastAPI's default `422`; the handler in `core/errors.py` does the mapping.
- Errors use RFC 7807 `application/problem+json` (`type`, `title`, `status`, `detail`, plus `errors: {field: [messages]}` for validation). Services raise `NotFoundError` / `ConflictError`; the registered handlers map them. Routes do not hand-roll error responses (except the small paging check that uses `problem()`).
- Validate with Pydantic constraints (`Field(ge=..)`, `StringConstraints`, `min_length`), not manual `if` chains in routes.
- List endpoints support pagination (`?page=1&pageSize=20`, max 100) and return `{ data: [...], meta: { page, pageSize, total } }`.
- Use `def` routes with the sync SQLAlchemy session (FastAPI runs them in a threadpool). Only use `async def` if every call inside is truly async.
- One `Session` per request through the `get_db` dependency; no module-level sessions.
- CORS: allow only the Angular dev origin (`http://localhost:4200`) by default; configure through `EMS_CORS_ORIGINS`.
- Config comes from `EMS_*` environment variables or an uncommitted `.env` (`core/config.py`). No secrets in code or committed files.
- OpenAPI is automatic: Swagger UI at `/docs`, schema at `/openapi.json`. Keep `tags`, `response_model` and `responses` accurate so it stays useful.
- On the Angular side, all calls go through `src/store/employee-api.ts`, which holds the base path `/api/v1`, so a version bump is a one-line change. `proxy.conf.json` forwards `/api` to `http://localhost:8000`.

## 5. Before opening the PR

From `backend/` (create the venv once: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`):

```
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest
```

Then start the API (`.venv/bin/uvicorn app.main:app --port 8000`) and exercise the new endpoint with `curl` (check status code and body, including one error case). Put the results in the PR's Testing section.
