from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration read from environment variables (prefix EMS_) or a local .env file."""

    model_config = SettingsConfigDict(env_prefix="EMS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./employees.db"
    cors_origins: list[str] = ["http://localhost:4200"]
    seed_data: bool = True


settings = Settings()
