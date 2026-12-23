from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from environment variables / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Job Application Tracker API"
    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://jobtracker:jobtracker@localhost:5432/jobtracker"
    )
    jwt_secret: str = "dev-only-secret-change-me-in-production-please"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    @field_validator("database_url", mode="before")
    @classmethod
    def normalise_database_url(cls, value: str) -> str:
        """Accept Neon/Render-style URLs and pin the psycopg driver."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                value = "postgresql+psycopg://" + value[len("postgres://"):]
            elif value.startswith("postgresql://"):
                value = (
                    "postgresql+psycopg://" + value[len("postgresql://"):]
                )
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
