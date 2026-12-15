from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.schemas.employee import Text100

Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class RegisterRequest(BaseModel):
    name: Text100
    email: EmailStr = Field(max_length=254)
    password: Password


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str


class TokenResponse(BaseModel):
    # camelCase is the wire format the Angular app expects
    accessToken: str  # noqa: N815
    tokenType: str = "bearer"  # noqa: N815
    expiresIn: int  # noqa: N815 - seconds
    user: UserResponse
