# Employee Management API

ASP.NET Core Web API (.NET 10) for the Angular app. Built per the `backend-api` skill: URL-versioned (`/api/v1/*`) and layered.

## Layout
`Api` (controllers) -> `Services` (business rules) -> `Data` (EF Core repositories) -> `Domain` (entities). Tests live in `tests/`.

## Run
```
cd api
dotnet run --project src/EmployeeManagement.Api --urls http://localhost:5158
```
In Development the SQLite database (`employees.db`) is created and seeded with 3 employees automatically. CORS allows `http://localhost:4200`. OpenAPI document: `/openapi/v1.json`.

## Endpoints (v1)
| Method | Path | Success | Errors |
|---|---|---|---|
| GET | `/api/v1/employees?page=1&pageSize=20` | 200 `{ data: [...], meta: { page, pageSize, total } }` | 400 invalid paging |
| GET | `/api/v1/employees/{id}` | 200 employee | 404 |
| POST | `/api/v1/employees` | 201 employee + `Location` | 400 |
| PUT | `/api/v1/employees/{id}` | 200 employee | 400, 404 |
| DELETE | `/api/v1/employees/{id}` | 204 | 404 |

Employee JSON: `{ "id": 1, "name": "...", "role": "...", "age": 30, "projects": ["..."] }`. Request bodies omit `id` (assigned by the database): `name` and `role` required (max 100), `age` 16-100, `projects` at least one. Errors are RFC 7807 `application/problem+json`. Unversioned paths (`/api/employees`) return 404.

## Checks
```
dotnet build
dotnet test
dotnet format --verify-no-changes
```

## Migrations
```
dotnet tool restore
dotnet tool run dotnet-ef migrations add <Name> -p src/EmployeeManagement.Data -s src/EmployeeManagement.Api -o Migrations
```
