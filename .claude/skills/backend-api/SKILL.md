---
name: backend-api
description: Use when creating, changing, or reviewing backend REST API endpoints (ASP.NET Core / .NET) for this project. Enforces URL versioning (/api/v1/*) and a layered layout (Api controllers -> Services -> Data repositories -> Domain models), with DTO validation, consistent responses, and tests per layer.
---

# Backend API (.NET)

Builds on the `git-workflow` skill for branch, commit and PR steps.

The backend does not exist yet; the Angular app currently keeps data in `src/store/employee-store.ts`. Create it in a top-level `api/` folder (separate from `src/`, the Angular app) as an ASP.NET Core Web API on the current .NET LTS, with controllers, EF Core for data access, and xUnit for tests.

## 1. Versioned URLs (mandatory)

Every endpoint lives under `/api/v<major>/`. No unversioned routes.

```
GET    /api/v1/employees
GET    /api/v1/employees/{id}
POST   /api/v1/employees
PUT    /api/v1/employees/{id}
DELETE /api/v1/employees/{id}
```

Use the `Asp.Versioning.Mvc` package, with the version in the URL segment:

```csharp
// Program.cs
builder.Services.AddApiVersioning(o =>
{
    o.DefaultApiVersion = new ApiVersion(1, 0);
    o.AssumeDefaultVersionWhenUnspecified = false;   // no unversioned calls
    o.ReportApiVersions = true;
    o.ApiVersionReader = new UrlSegmentApiVersionReader();
}).AddMvc();

// Controllers/V1/EmployeesController.cs
[ApiController]
[ApiVersion("1.0")]
[Route("api/v{version:apiVersion}/employees")]
public class EmployeesController : ControllerBase { ... }
```

- Plural, lowercase resource names; no verbs in paths.
- Add `V2` controllers (new folder `Controllers/V2/`, `[ApiVersion("2.0")]`) only for breaking changes (removed/renamed fields, changed semantics). Additive changes stay in the current version.
- Keep the old version working until the Angular app has moved off it; mark it `[ApiVersion("1.0", Deprecated = true)]` when its replacement ships.

## 2. Layered layout

One solution, one project per layer, so dependency direction is enforced by project references.

```
api/
  EmployeeManagement.sln
  src/
    EmployeeManagement.Api/            # presentation: HTTP only
      Controllers/V1/EmployeesController.cs
      Dtos/V1/                         # request/response records + validation
      Middleware/                      # global exception handler, logging
      Mapping/                         # entity <-> DTO mapping
      Program.cs                       # DI, versioning, CORS, Swagger
    EmployeeManagement.Services/       # business rules
      Interfaces/IEmployeeService.cs
      EmployeeService.cs
      Exceptions/                      # NotFoundException, ConflictException ...
    EmployeeManagement.Data/           # persistence
      Interfaces/IEmployeeRepository.cs
      Repositories/EmployeeRepository.cs
      AppDbContext.cs
      Configurations/                  # EF entity configurations
      Migrations/
    EmployeeManagement.Domain/         # entities, no dependencies
      Employee.cs
  tests/
    EmployeeManagement.Services.Tests/ # unit: services with mocked repositories
    EmployeeManagement.Api.Tests/      # integration: WebApplicationFactory, real routes
```

Project references run one way: `Api -> Services -> Data -> Domain`. A lower layer never references a higher one. Interfaces live with their consumer's layer contract and are registered in `Program.cs`.

| Layer | Does | Must not |
|---|---|---|
| Api (controllers) | bind and validate request DTOs, call one service method, return `ActionResult` with the right status | contain business rules, use `DbContext` or entities directly |
| Services | business rules, orchestration, throw domain exceptions | know about HTTP (`HttpContext`, `IActionResult`) |
| Data (repositories) | queries and persistence via EF Core | contain business rules |
| Domain | entities and value rules | reference any other project |

## 3. Adding an endpoint (checklist)

1. Entity change in `Domain`; EF configuration and a migration in `Data` (`dotnet ef migrations add <Name>`).
2. Repository interface + implementation in `Data`.
3. Service interface + implementation in `Services`.
4. Request/response DTOs and mapping in `Api` (never return entities).
5. Controller action in `Controllers/V1/`, with `[ProducesResponseType]` for each status code.
6. Register new services/repositories in `Program.cs`.
7. Tests: unit test for the service, integration test for the route.
8. Document the endpoint (method, path, request, responses) in `api/README.md`.

## 4. Conventions

- Match the frontend's `Employee` shape (`id`, `name`, `role`, `age`, `projects[]`) unless the task changes it; JSON is camelCase (the ASP.NET default). If the shape changes, update the Angular interface in the same PR or note the follow-up.
- Use `async`/`await` with `CancellationToken` all the way down; repository and service methods return `Task<...>`.
- Status codes: `200` read/update, `201` create (`CreatedAtAction`, sets `Location`), `204` delete, `400` validation error, `404` not found, `409` conflict, `500` unexpected.
- Errors use RFC 7807 `ProblemDetails`. Services throw typed exceptions; one global exception handler (`IExceptionHandler`) maps them to `ProblemDetails`. Controllers do not hand-roll error responses.
- Validate request DTOs with data annotations or FluentValidation; `[ApiController]` returns `400` automatically for invalid models.
- List endpoints support pagination (`?page=1&pageSize=20`) and return totals in the response envelope.
- Use constructor injection only; no static access to services or the `DbContext`. Register the `DbContext` as scoped.
- CORS: allow only the Angular dev origin (`http://localhost:4200`) in development; configure via `appsettings`.
- No secrets in code or committed `appsettings.*.json`; use user-secrets locally and environment variables elsewhere.
- Enable Swagger/OpenAPI with one document per API version.
- On the Angular side, route all calls through a single API service holding the base path `/api/v1`, so a version bump is a one-line change.

## 5. Before opening the PR

From `api/`, run:

```
dotnet build
dotnet test
dotnet format --verify-no-changes
```

Then start the API (`dotnet run --project src/EmployeeManagement.Api`) and exercise the new endpoint with `curl` (check status code and body, including one error case). Put the results in the PR's Testing section.
