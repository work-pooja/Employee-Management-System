from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.repositories.employee_repository import EmployeeRepository
from app.services.employee_service import EmployeeService


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


def get_employee_service(session: Session = Depends(get_db)) -> EmployeeService:
    return EmployeeService(EmployeeRepository(session))
