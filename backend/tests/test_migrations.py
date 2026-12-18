import os
import subprocess
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_migration_connection_failure_is_nonzero() -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL"] = (
        "postgresql+psycopg://musdaa_migrate:unused@127.0.0.1:1/musdaa?connect_timeout=2"
    )
    environment["APP_ENV"] = "development"
    environment["RUNTIME_DATABASE_USER"] = "musdaa_runtime"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode != 0


def test_alembic_production_rejects_placeholder_credentials(tmp_path: object) -> None:
    alembic_config = Path(BACKEND_ROOT / "alembic.ini")
    environment = os.environ.copy()
    environment["APP_ENV"] = "production"
    environment["DATABASE_URL"] = (
        "postgresql+psycopg://musdaa_migrate:change-me-migration@127.0.0.1:1/musdaa"
    )
    environment["MIGRATION_DATABASE_PASSWORD"] = "change-me-migration"
    environment["POSTGRES_SUPERUSER_PASSWORD"] = "change-me-superuser"
    environment["RUNTIME_DATABASE_PASSWORD"] = "change-me-runtime"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(alembic_config), "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode != 0
    assert "change-me-" not in result.stderr


def test_deliberately_failing_migration_script_is_nonzero(tmp_path: object) -> None:
    tmp_path = Path(str(tmp_path))
    alembic_dir = tmp_path / "alembic"
    versions_dir = alembic_dir / "versions"
    versions_dir.mkdir(parents=True)
    (alembic_dir / "env.py").write_text(
        "\n".join(
            [
                "from alembic import context",
                "config = context.config",
                "context.configure(url=config.get_main_option('sqlalchemy.url'),",
                "                 target_metadata=None,",
                "                 literal_binds=True)",
                "with context.begin_transaction():",
                "    context.run_migrations()",
            ]
        ),
        encoding="utf-8",
    )
    (versions_dir / "0001_fail.py").write_text(
        "\n".join(
            [
                '"""Deliberately failing test migration."""',
                'revision = "0001_fail"',
                "down_revision = None",
                "branch_labels = None",
                "depends_on = None",
                "",
                "def upgrade() -> None:",
                '    raise RuntimeError("deliberate migration failure")',
                "",
                "def downgrade() -> None:",
                "    pass",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "alembic.ini").write_text(
        f"[alembic]\nscript_location = {alembic_dir.as_posix()}\nsqlalchemy.url = sqlite://\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(tmp_path / "alembic.ini"), "upgrade", "head"],
        cwd=BACKEND_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode != 0
