from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.employee import Employee


class EmployeeRepository:
    """Persistence only: queries and commits, no business rules."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self, page: int, page_size: int) -> tuple[list[Employee], int]:
        total = self.session.scalar(select(func.count()).select_from(Employee)) or 0
        stmt = (
            select(Employee).order_by(Employee.id).offset((page - 1) * page_size).limit(page_size)
        )
        return list(self.session.scalars(stmt)), total

    def get(self, employee_id: int) -> Employee | None:
        return self.session.get(Employee, employee_id)

    def add(self, employee: Employee) -> Employee:
        self.session.add(employee)
        self.session.commit()
        return employee

    def save(self, employee: Employee) -> Employee:
        self.session.commit()
        return employee

    def delete(self, employee: Employee) -> None:
        self.session.delete(employee)
        self.session.commit()
