from __future__ import annotations

import os
import sys
from urllib.parse import urlparse

PLACEHOLDER_CREDENTIALS = {
    "change-me-superuser",
    "change-me-migration",
    "change-me-runtime",
}


def main() -> int:
    app_env = os.getenv("APP_ENV", "").strip().lower()
    if app_env not in {"development", "test", "production"}:
        print(
            "Configuration rejected: APP_ENV must be development, test, or production",
            file=sys.stderr,
        )
        return 1
    if app_env != "production":
        return 0

    database_url = os.getenv("DATABASE_URL", "")
    parsed = urlparse(database_url)
    runtime_password = os.getenv("RUNTIME_DATABASE_PASSWORD", "")
    if (
        not parsed.password
        or parsed.password in PLACEHOLDER_CREDENTIALS
        or not runtime_password
        or runtime_password in PLACEHOLDER_CREDENTIALS
    ):
        print(
            "Production configuration rejected: database credential is missing or a placeholder",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
