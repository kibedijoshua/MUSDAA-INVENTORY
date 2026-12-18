# Musdaa Inventory

Stage 1A provides the project and development foundation only. Authentication,
authorization, associations, departments, assets and other business features
are intentionally excluded.

## Prerequisites

- Python 3.12
- Node.js 22 LTS
- Docker Engine with Compose

## Local setup

Copy `.env.example` to `.env`, replace example passwords, and start PostgreSQL:

```sh
cp .env.example .env
docker compose --env-file .env up -d postgres
```

Run migrations explicitly through the one-shot migration service:

```sh
docker compose --env-file .env run --rm migrate
```

Start the application runtime services:

```sh
docker compose --env-file .env up backend frontend
```

The backend is available at `http://localhost:8000`, with liveness at
`/health/live` and readiness at `/health/ready`. The frontend is available at
`http://localhost:5173`.
PostgreSQL is published on host port `55432` to avoid common local port conflicts.

Do not start the backend relying on automatic migrations. Migration failure
must be visible and prevents backend readiness.

## Database roles

The PostgreSQL initializer creates `musdaa_migrate` and `musdaa_runtime` roles.
The migration role is used only by the one-shot migrate service. It owns the
Alembic state and has database/schema DDL privileges required for migrations.
The runtime role connects to PostgreSQL but cannot run DDL or own application
tables. It receives only required schema/table privileges.

Migration and runtime credentials must be separated. Runtime environment must
never contain migration credentials.

The PostgreSQL role initialization script is run only by the official
PostgreSQL image during first initialization of an empty data volume. It is
not run again when an existing PostgreSQL volume starts. The script is also
safe to rerun manually against the initialized database; it creates missing
roles and updates their passwords/attributes. It does not delete databases,
roles, volumes or existing data.

The checked-in `.env.example` is development-only and contains placeholder
credentials. Production deployments must provide real secrets and set
`APP_ENV=production` (or `prod`). PostgreSQL initialization and application
containers reject missing/placeholder `change-me-*` database credentials.
Do not copy `.env.example` unchanged into production.

## Testing

Backend:

```sh
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pytest
.venv/Scripts/ruff check app tests
.venv/Scripts/mypy app tests
```

Frontend:

```sh
cd frontend
npm ci
npm test
npm run lint
npm run format
npm run typecheck
npm run build
```

## Dependency updates

Backend direct dependencies are pinned in `requirements.txt` and transitive
dependencies are recorded in `requirements.lock`. Frontend dependencies are
pinned in `package.json` and `package-lock.json`. Updates should be reviewed,
tested, and committed together with lockfile changes.

## Shutdown

```sh
docker compose --env-file .env down
```

Use `docker compose down -v` only when deletion of development PostgreSQL data
is intentional.

