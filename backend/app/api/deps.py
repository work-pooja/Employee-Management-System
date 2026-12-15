from collections.abc import Iterator

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, UnauthorizedError
from app.models.user import User
from app.repositories.employee_repository import EmployeeRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.employee_service import EmployeeService

# auto_error=False so we return our own RFC 7807 401 instead of FastAPI's default body.
bearer_scheme = HTTPBearer(auto_error=False)


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


def get_employee_service(session: Session = Depends(get_db)) -> EmployeeService:
    return EmployeeService(EmployeeRepository(session))


def get_auth_service(request: Request, session: Session = Depends(get_db)) -> AuthService:
    settings = request.app.state.settings
    return AuthService(UserRepository(session), settings.jwt_secret, settings.access_token_minutes)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    service: AuthService = Depends(get_auth_service),
) -> User:
    """Authentication: who is calling? Raises 401 if not signed in."""
    if credentials is None:
        raise UnauthorizedError("Authentication required.")
    return service.user_from_token(credentials.credentials)


def require_role(*roles: str):
    """Authorization: is the signed-in user allowed? Raises 403 if not."""

    def check(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise ForbiddenError("You do not have permission to do this.")
        return user

    return check
