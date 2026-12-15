from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_employee_service, require_role
from app.core.errors import problem
from app.models.user import ROLE_ADMIN
from app.schemas.employee import EmployeeRequest, EmployeeResponse, PagedEmployees, PageMeta
from app.services.employee_service import EmployeeService

router = APIRouter(prefix="/employees", tags=["employees"])

MAX_PAGE_SIZE = 100
NOT_FOUND = {404: {"description": "Employee not found"}}
ADMIN_ONLY = [Depends(require_role(ROLE_ADMIN))]  # viewers get 403


@router.get("", response_model=PagedEmployees, responses={400: {"description": "Invalid paging"}})
def list_employees(
    page: int = 1,
    pageSize: int = 20,  # noqa: N803 - query parameter name is part of the public contract
    service: EmployeeService = Depends(get_employee_service),
):
    if page < 1 or pageSize < 1 or pageSize > MAX_PAGE_SIZE:
        return problem(
            400,
            "Bad Request",
            f"page must be >= 1 and pageSize must be between 1 and {MAX_PAGE_SIZE}.",
        )
    items, total = service.list(page, pageSize)
    return PagedEmployees(
        data=[EmployeeResponse.model_validate(e) for e in items],
        meta=PageMeta(page=page, pageSize=pageSize, total=total),
    )


@router.get("/{employee_id}", response_model=EmployeeResponse, responses=NOT_FOUND)
def get_employee(employee_id: int, service: EmployeeService = Depends(get_employee_service)):
    return service.get(employee_id)


@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=ADMIN_ONLY,
)
def create_employee(
    body: EmployeeRequest,
    response: Response,
    service: EmployeeService = Depends(get_employee_service),
):
    created = service.create(body)
    response.headers["Location"] = f"/api/v1/employees/{created.id}"
    return created


@router.put(
    "/{employee_id}",
    response_model=EmployeeResponse,
    responses=NOT_FOUND,
    dependencies=ADMIN_ONLY,
)
def update_employee(
    employee_id: int,
    body: EmployeeRequest,
    service: EmployeeService = Depends(get_employee_service),
):
    return service.update(employee_id, body)


@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
    dependencies=ADMIN_ONLY,
)
def delete_employee(employee_id: int, service: EmployeeService = Depends(get_employee_service)):
    service.delete(employee_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
