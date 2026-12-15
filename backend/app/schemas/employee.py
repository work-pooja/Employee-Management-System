from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class EmployeeRequest(BaseModel):
    """Body for create/update. `id` is assigned by the database."""

    name: Text100
    role: Text100
    age: int = Field(ge=16, le=100)
    projects: list[Text100] = Field(min_length=1)


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    role: str
    age: int
    projects: list[str]


class PageMeta(BaseModel):
    page: int
    pageSize: int  # noqa: N815 - camelCase is the wire format the Angular app expects
    total: int


class PagedEmployees(BaseModel):
    data: list[EmployeeResponse]
    meta: PageMeta
