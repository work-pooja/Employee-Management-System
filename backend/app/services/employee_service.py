from app.core.errors import NotFoundError
from app.models.employee import Employee
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import EmployeeRequest


class EmployeeService:
    """Business rules. Knows nothing about HTTP."""

    def __init__(self, repository: EmployeeRepository) -> None:
        self.repository = repository

    def list(self, page: int, page_size: int) -> tuple[list[Employee], int]:
        return self.repository.list(page, page_size)

    def get(self, employee_id: int) -> Employee:
        employee = self.repository.get(employee_id)
        if employee is None:
            raise NotFoundError(f"Employee {employee_id} was not found.")
        return employee

    def create(self, data: EmployeeRequest) -> Employee:
        return self.repository.add(Employee(**data.model_dump()))

    def update(self, employee_id: int, data: EmployeeRequest) -> Employee:
        employee = self.get(employee_id)
        for field, value in data.model_dump().items():
            setattr(employee, field, value)
        return self.repository.save(employee)

    def delete(self, employee_id: int) -> None:
        self.repository.delete(self.get(employee_id))
