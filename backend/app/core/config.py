from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"]
    log_level: str = "INFO"
    database_url: str
    runtime_database_password: str | None = None
    backend_cors_origins: str = "http://localhost:5173"
    required_schema_revision: str = "0001_stage1a"

    @model_validator(mode="after")
    def reject_placeholder_production_credentials(self) -> "Settings":
        if self.app_env.lower() not in {"production", "prod"}:
            return self

        parsed = urlparse(self.database_url)
        placeholder_passwords = {
            "change-me-superuser",
            "change-me-migration",
            "change-me-runtime",
        }
        if (
            not parsed.password
            or parsed.password in placeholder_passwords
            or not self.runtime_database_password
            or self.runtime_database_password in placeholder_passwords
        ):
            raise ValueError(
                "Production configuration rejected: database credential is missing or a placeholder"
            )
        return self

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
