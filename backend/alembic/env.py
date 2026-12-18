from __future__ import annotations

import os
from logging.config import fileConfig
from urllib.parse import urlparse

from sqlalchemy import engine_from_config, pool

from alembic import context

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("DATABASE_URL is required")

app_env = os.getenv("APP_ENV", "")
if app_env not in {"development", "test", "production"}:
    raise RuntimeError("APP_ENV must be development, test, or production")

if app_env == "production":
    placeholders = {
        "change-me-superuser",
        "change-me-migration",
        "change-me-runtime",
    }
    migration_password = urlparse(database_url).password
    relevant_passwords = (
        migration_password,
        os.getenv("MIGRATION_DATABASE_PASSWORD"),
        os.getenv("POSTGRES_SUPERUSER_PASSWORD"),
        os.getenv("RUNTIME_DATABASE_PASSWORD"),
    )
    if any(not password or password in placeholders for password in relevant_passwords):
        raise RuntimeError(
            "Production configuration rejected: required database credential "
            "is missing or a placeholder"
        )

config.set_main_option("sqlalchemy.url", database_url)
target_metadata = None


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

        runtime_role = os.getenv("RUNTIME_DATABASE_USER")
        if runtime_role:
            preparer = connection.dialect.identifier_preparer
            quoted_role = preparer.quote(runtime_role)
            connection.exec_driver_sql(f"GRANT USAGE ON SCHEMA app TO {quoted_role}")
            connection.exec_driver_sql(
                f"GRANT SELECT ON TABLE public.alembic_version TO {quoted_role}"
            )
        connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
