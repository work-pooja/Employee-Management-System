---
name: backend-api
description: Use when creating, changing, or reviewing backend REST API endpoints for this project. Enforces URL versioning (/api/v1/*) and a layered layout (routes -> controllers -> services -> repositories -> models), with DTO validation, consistent responses, and tests per layer.
---

# Backend API

Builds on the `git-workflow` skill for branch, commit and PR steps.

The backend does not exist yet; the Angular app currently keeps data in `src/store/employee-store.ts`. Put the backend in a top-level `api/` folder (separate from `src/`, which is the Angular app). Default stack is Node.js + TypeScript; if another stack is chosen, keep the same layers and URL rules and translate the file names.

## 1. Versioned URLs (mandatory)

Every endpoint lives under `/api/v<major>/`. No unversioned routes.

```
GET    /api/v1/employees
GET    /api/v1/employees/:id
POST   /api/v1/employees
PUT    /api/v1/employees/:id
DELETE /api/v1/employees/:id
```

- Plural, lowercase, kebab-case resource names; no verbs in paths.
- Bump to `/api/v2` only for breaking changes (removed/renamed fields, changed semantics). Additive changes stay in the current version.
- Keep the old version working until the Angular app has moved off it.
- Mount each version in one place (`routes/v1/index.ts`) so the prefix is defined once.

## 2. Layered layout

```
api/src/
  routes/
    v1/
      index.ts              # mounts all v1 routers under /api/v1
      employee.routes.ts    # path + HTTP verb -> controller method
  controllers/              # HTTP only: parse request, call service, shape response
    employee.controller.ts
  services/                 # business rules; no req/res, no SQL
    employee.service.ts
  repositories/             # data access only; the only layer that touches the DB
    employee.repository.ts
  models/                   # entities / DB schema
    employee.model.ts
  dtos/                     # request/response shapes + validation
    employee.dto.ts
  middleware/               # validation, error handler, auth, logging
  config/                   # env, DB connection
  app.ts                    # builds the app, mounts /api/v1
  server.ts                 # starts listening
api/tests/
  unit/                     # services (mock repositories), controllers (mock services)
  integration/              # routes end-to-end against a test DB
```

Dependency direction is one-way: `routes -> controllers -> services -> repositories -> models`. A layer never imports from a layer above it.

| Layer | Does | Must not |
|---|---|---|
| routes | map verb + path to a controller, attach middleware | contain logic |
| controller | read params/body, call one service method, set status code | contain business rules or touch the DB |
| service | business rules, orchestration, throw domain errors | know about HTTP (`req`, `res`, status codes) |
| repository | queries and persistence | contain business rules |
| model/DTO | data shape and validation | call other layers |

## 3. Adding an endpoint (checklist)

1. Define or extend the DTO in `dtos/` and the model in `models/`.
2. Repository method in `repositories/`.
3. Service method in `services/` with the business rules.
4. Controller method in `controllers/`.
5. Route in `routes/v1/<resource>.routes.ts`, registered in `routes/v1/index.ts`.
6. Tests: unit test for the service, integration test for the route.
7. Document the endpoint (method, path, request, responses) in `api/README.md`.

## 4. Conventions

- Match the frontend's `Employee` shape (`id`, `name`, `role`, `age`, `projects[]`) unless the task changes it; if it changes, update the Angular interface in the same PR or note the follow-up.
- Status codes: `200` read/update, `201` create (with `Location` header), `204` delete, `400` validation error, `404` not found, `409` conflict, `500` unexpected.
- Success body: `{ "data": ... }`. Error body: `{ "error": { "code": "EMPLOYEE_NOT_FOUND", "message": "...", "details": [...] } }`.
- Validate every request body, params and query at the edge (middleware + DTO) before the controller runs.
- Services throw typed domain errors (`NotFoundError`, `ValidationError`, `ConflictError`); one error-handling middleware maps them to status codes. Controllers do not hand-roll error responses.
- List endpoints support pagination (`?page=1&limit=20`) and return the totals in `meta`.
- CORS: allow only the Angular dev origin (`http://localhost:4200`) in development; configure via env.
- No secrets in code; read from env through `config/`.
- Run the Angular app's calls through a single API service that holds the base path `/api/v1`, so a version bump is a one-line change.

## 5. Before opening the PR

Run the API's build, lint and tests, and exercise the new endpoint with `curl` against the running server (check status code and body, including one error case). Put the results in the PR's Testing section.
