import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_placeholder_database_password() -> None:
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            database_url="postgresql+psycopg://musdaa_runtime:change-me-runtime@db/musdaa",
            runtime_database_password="change-me-runtime",
        )


def test_production_accepts_non_placeholder_database_password() -> None:
    settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://musdaa_runtime:real-secret@db/musdaa",
        runtime_database_password="real-secret",
    )
    assert settings.app_env == "production"


def test_missing_app_env_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)
    with pytest.raises(ValidationError):
        Settings.model_validate(
            {"database_url": "postgresql+psycopg://musdaa_runtime:real-secret@db/musdaa"}
        )


def test_invalid_app_env_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings.model_validate(
            {
                "app_env": "prod",
                "database_url": "postgresql+psycopg://musdaa_runtime:real-secret@db/musdaa",
            }
        )


def test_explicit_development_is_accepted() -> None:
    settings = Settings(
        app_env="development",
        database_url="postgresql+psycopg://musdaa_runtime:change-me-runtime@db/musdaa",
    )
    assert settings.app_env == "development"


def test_production_container_guard_rejects_placeholder() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    guard = backend_root / "scripts" / "check_production_config.py"
    environment = os.environ.copy()
    environment["APP_ENV"] = "production"
    environment["DATABASE_URL"] = "postgresql+psycopg://musdaa_runtime:change-me-runtime@db/musdaa"
    environment["RUNTIME_DATABASE_PASSWORD"] = "change-me-runtime"
    result = subprocess.run(
        [sys.executable, str(guard)],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode != 0
    assert "database credential" in result.stderr
    assert "change-me-runtime" not in result.stderr


@pytest.mark.parametrize("app_env", ["", "invalid", "prod"])
def test_container_guard_rejects_missing_or_invalid_app_env(app_env: str) -> None:
    backend_root = Path(__file__).resolve().parents[1]
    guard = backend_root / "scripts" / "check_production_config.py"
    environment = os.environ.copy()
    if app_env:
        environment["APP_ENV"] = app_env
    else:
        environment.pop("APP_ENV", None)
    result = subprocess.run(
        [sys.executable, str(guard)],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode != 0


def test_container_guard_accepts_explicit_development() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    guard = backend_root / "scripts" / "check_production_config.py"
    environment = os.environ.copy()
    environment["APP_ENV"] = "development"
    result = subprocess.run(
        [sys.executable, str(guard)],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 0
