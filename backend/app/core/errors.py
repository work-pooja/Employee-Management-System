from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base class for errors the services raise; mapped to RFC 7807 responses."""

    status_code = 500
    title = "Internal Server Error"
    headers: dict[str, str] | None = None

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFoundError(AppError):
    status_code = 404
    title = "Not Found"


class UnauthorizedError(AppError):
    """Caller is not authenticated (missing, invalid or expired credentials)."""

    status_code = 401
    title = "Unauthorized"
    headers = {"WWW-Authenticate": "Bearer"}


class ForbiddenError(AppError):
    """Caller is authenticated but not allowed to do this."""

    status_code = 403
    title = "Forbidden"


class ConflictError(AppError):
    status_code = 409
    title = "Conflict"


def problem(
    status: int,
    title: str,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
    **extra,
) -> JSONResponse:
    body = {"type": "about:blank", "title": title, "status": status, **extra}
    if detail:
        body["detail"] = detail
    return JSONResponse(
        body, status_code=status, media_type="application/problem+json", headers=headers
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return problem(exc.status_code, exc.title, exc.detail, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors: dict[str, list[str]] = {}
        for err in exc.errors():
            # loc looks like ("body", "name") or ("body", "projects", 0)
            field = ".".join(str(p) for p in err["loc"] if p != "body") or "request"
            errors.setdefault(field, []).append(err["msg"])
        return problem(400, "One or more validation errors occurred.", errors=errors)

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, __: Exception) -> JSONResponse:
        return problem(500, "Internal Server Error", "An unexpected error occurred.")
