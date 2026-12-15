from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import ROLE_VIEWER, User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest


def normalize_email(email: str) -> str:
    return email.strip().lower()


class AuthService:
    """Authentication rules. Knows nothing about HTTP."""

    def __init__(self, users: UserRepository, jwt_secret: str, token_minutes: int) -> None:
        self.users = users
        self.jwt_secret = jwt_secret
        self.token_minutes = token_minutes

    @property
    def expires_in(self) -> int:
        return self.token_minutes * 60

    def register(self, data: RegisterRequest) -> User:
        email = normalize_email(data.email)
        if self.users.get_by_email(email) is not None:
            raise ConflictError("An account with this email already exists.")
        # Self-service sign-up always gets the lowest role.
        user = User(
            name=data.name,
            email=email,
            password_hash=hash_password(data.password),
            role=ROLE_VIEWER,
        )
        return self.users.add(user)

    def login(self, email: str, password: str) -> tuple[User, str]:
        user = self.users.get_by_email(normalize_email(email))
        # Always run a hash check so unknown emails and wrong passwords look the same.
        valid = verify_password(user.password_hash if user else DUMMY_HASH, password)
        if user is None or not valid:
            raise UnauthorizedError("Invalid email or password.")
        token = create_access_token(user.id, self.jwt_secret, self.token_minutes)
        return user, token

    def user_from_token(self, token: str) -> User:
        user_id = decode_access_token(token, self.jwt_secret)
        user = self.users.get(user_id) if user_id is not None else None
        if user is None:
            raise UnauthorizedError("Invalid or expired token.")
        return user
