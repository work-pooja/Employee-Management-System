from fastapi import APIRouter, Depends, status

from app.api.deps import current_user, get_auth_service
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Email already registered"}},
)
def register(body: RegisterRequest, service: AuthService = Depends(get_auth_service)):
    return service.register(body)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={401: {"description": "Invalid email or password"}},
)
def login(body: LoginRequest, service: AuthService = Depends(get_auth_service)):
    user, token = service.login(body.email, body.password)
    return TokenResponse(
        accessToken=token,
        expiresIn=service.expires_in,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse, responses={401: {"description": "Not signed in"}})
def me(user: User = Depends(current_user)):
    return user
