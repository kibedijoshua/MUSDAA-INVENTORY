import os
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    result = subprocess.run(
        ["docker", "info"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    return result.returncode == 0


@pytest.mark.skipif(not docker_available(), reason="Docker daemon is not available")
def test_failed_migration_prevents_backend_start(tmp_path: object) -> None:
    tmp_path = Path(str(tmp_path))
    project_name = f"stage1a-migration-failure-{os.getpid()}"
    override = tmp_path / "compose.override.yml"
    override.write_text(
        "\n".join(
            [
                "services:",
                "  postgres:",
                "    ports: []",
                "  migrate:",
                "    environment:",
                "      DATABASE_URL: postgresql+psycopg://musdaa_migrate:wrong-password@postgres:5432/musdaa",
            ]
        ),
        encoding="utf-8",
    )
    base = [
        "docker",
        "compose",
        "-p",
        project_name,
        "-f",
        str(PROJECT_ROOT / "docker-compose.yml"),
        "-f",
        str(override),
    ]
    environment = os.environ.copy()
    environment["COMPOSE_PROJECT_NAME"] = project_name

    try:
        start = subprocess.run(
            base
            + ["--env-file", str(PROJECT_ROOT / ".env.example"), "up", "-d", "--build", "backend"],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        ps = subprocess.run(
            base + ["--env-file", str(PROJECT_ROOT / ".env.example"), "ps", "--all", "backend"],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert start.returncode != 0
        backend_status = ps.stdout.lower()
        assert "running" not in backend_status
        assert "up (" not in backend_status
        assert "healthy" not in backend_status
    finally:
        subprocess.run(
            base
            + ["--env-file", str(PROJECT_ROOT / ".env.example"), "down", "-v", "--remove-orphans"],
            cwd=PROJECT_ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
