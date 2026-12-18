from types import TracebackType

import pytest
from fastapi.testclient import TestClient

from app.main import app


class SuccessfulConnection:
    def __enter__(self) -> "SuccessfulConnection":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        return None

    def execute(self, statement: object) -> "SuccessfulConnection":
        return self

    def scalar_one_or_none(self) -> str | None:
        return "0001_stage1a"

    def scalar_one(self) -> bool:
        return True


class RevisionMismatchConnection(SuccessfulConnection):
    def scalar_one_or_none(self) -> str:
        return "different_revision"


class IncompleteMigrationConnection(SuccessfulConnection):
    def scalar_one_or_none(self) -> str | None:
        return None


def test_liveness_does_not_require_database() -> None:
    client = TestClient(app)
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_reports_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.infrastructure.db.session import engine

    monkeypatch.setattr(engine, "connect", lambda: SuccessfulConnection())
    client = TestClient(app)
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_reports_database_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.infrastructure.db.session import engine

    def unavailable() -> None:
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(engine, "connect", unavailable)
    client = TestClient(app)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["reason"] == "database_unavailable"


def test_readiness_fails_when_revision_mismatches(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.infrastructure.db.session import engine

    monkeypatch.setattr(engine, "connect", lambda: RevisionMismatchConnection())
    client = TestClient(app)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["reason"] == "required_schema_unavailable"


def test_readiness_fails_when_migration_not_completed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.infrastructure.db.session import engine

    monkeypatch.setattr(engine, "connect", lambda: IncompleteMigrationConnection())
    client = TestClient(app)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["reason"] == "required_schema_unavailable"
