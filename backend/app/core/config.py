import secrets

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration read from environment variables (prefix EMS_) or a local .env file."""

    model_config = SettingsConfigDict(env_prefix="EMS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./employees.db"
    cors_origins: list[str] = ["http://localhost:4200"]
    seed_data: bool = True

    # Auth. Set EMS_JWT_SECRET in any shared/prod environment; the random default only
    # lives for one process, so tokens stop working after a restart.
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    access_token_minutes: int = 60
    # Optional bootstrap admin, created at startup if the email is not registered yet.
    admin_email: str | None = None
    admin_password: str | None = None


settings = Settings()
