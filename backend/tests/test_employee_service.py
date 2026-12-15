import pytest

from app.core.errors import NotFoundError
from app.models.employee import Employee
from app.schemas.employee import EmployeeRequest
from app.services.employee_service import EmployeeService


class FakeRepository:
    def __init__(self):
        self.items: dict[int, Employee] = {}
        self.next_id = 1

    def list(self, page, page_size):
        items = sorted(self.items.values(), key=lambda e: e.id)
        return items[(page - 1) * page_size : page * page_size], len(items)

    def get(self, employee_id):
        return self.items.get(employee_id)

    def add(self, employee):
        employee.id = self.next_id
        self.next_id += 1
        self.items[employee.id] = employee
        return employee

    def save(self, employee):
        return employee

    def delete(self, employee):
        del self.items[employee.id]


DATA = EmployeeRequest(name="Sam", role="QA", age=29, projects=["P"])


@pytest.fixture
def service():
    return EmployeeService(FakeRepository())


def test_create_assigns_id(service):
    assert service.create(DATA).id == 1


def test_get_missing_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.get(1)


def test_update_changes_fields(service):
    service.create(DATA)
    updated = service.update(1, EmployeeRequest(name="Max", role="Dev", age=40, projects=["Q"]))
    assert (updated.name, updated.role, updated.age, updated.projects) == ("Max", "Dev", 40, ["Q"])


def test_update_missing_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.update(1, DATA)


def test_delete_removes(service):
    service.create(DATA)
    service.delete(1)
    with pytest.raises(NotFoundError):
        service.get(1)
