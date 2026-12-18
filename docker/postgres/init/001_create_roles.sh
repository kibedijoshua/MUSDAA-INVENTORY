#!/bin/bash
set -euo pipefail

# This script is executed by the official PostgreSQL image only while
# initializing an empty data volume. It is not executed when an existing
# PostgreSQL data volume starts.

app_env="${APP_ENV:-}"
if [[ "$app_env" != "development" && "$app_env" != "test" && "$app_env" != "production" ]]; then
  echo "Configuration rejected: APP_ENV must be development, test, or production" >&2
  exit 1
fi

if [[ "$app_env" == "production" ]]; then
  for value_name in POSTGRES_PASSWORD MIGRATION_DATABASE_PASSWORD RUNTIME_DATABASE_PASSWORD; do
    value="${!value_name:-}"
    if [[ -z "$value" || "$value" == change-me-* ]]; then
      echo "Production configuration rejected: required database credential is missing or a placeholder" >&2
      exit 1
    fi
  done
fi

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=migration_user="$MIGRATION_DATABASE_USER" \
  --set=migration_password="$MIGRATION_DATABASE_PASSWORD" \
  --set=runtime_user="$RUNTIME_DATABASE_USER" \
  --set=runtime_password="$RUNTIME_DATABASE_PASSWORD" \
  --set=db_name="$POSTGRES_DB" <<'SQL'
SELECT CASE WHEN to_regrole(:'migration_user') IS NULL THEN
  format(
    'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
    :'migration_user',
    :'migration_password'
  )
ELSE
  format(
    'ALTER ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
    :'migration_user',
    :'migration_password'
  )
END \gexec

SELECT CASE WHEN to_regrole(:'runtime_user') IS NULL THEN
  format(
    'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
    :'runtime_user',
    :'runtime_password'
  )
ELSE
  format(
    'ALTER ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT PASSWORD %L',
    :'runtime_user',
    :'runtime_password'
  )
END \gexec

SELECT format('GRANT CONNECT ON DATABASE %I TO %I', :'db_name', :'migration_user') \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', :'db_name', :'runtime_user') \gexec
SELECT format('GRANT CREATE ON DATABASE %I TO %I', :'db_name', :'migration_user') \gexec
SELECT format('GRANT USAGE, CREATE ON SCHEMA public TO %I', :'migration_user') \gexec
SQL

