#!/bin/bash
set -euo pipefail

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

exec /usr/local/bin/docker-entrypoint.sh postgres
