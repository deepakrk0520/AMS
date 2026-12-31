# ams-api

Backend of the AI Application Management System (AMS): Python 3.15, FastAPI, SQLAlchemy,
PostgreSQL, Redis and Celery. It collects alerts, manages incidents, and gives the later AI
backend what it needs. It contains no AI itself.

## Run

With Docker, from the repository root (see
[P5-T10](../../docs/tickets/P5-T10-testing-docs-docker.md) for the three secrets in `.env`):

```bash
docker compose --profile ams up -d --build
docker compose exec ams-api python -m ams.create_admin you@example.com "Your Name"
```

Then open http://localhost:8000/docs, choose "Authorize", and sign in with that email as
`username`.

For development, with database and Redis from Docker and [uv](https://docs.astral.sh/uv/):

```bash
docker compose --profile ams up -d ams-postgres ams-redis
cd ai/ams-api
uv sync
uv run --env-file ../../.env alembic upgrade head
uv run --env-file ../../.env uvicorn ams.main:app --reload
uv run --env-file ../../.env celery -A ams.tasks worker --beat --scheduler celery.beat:Scheduler     # second terminal
```

If `AMS_DB_PASSWORD` is not `change-me`, also set `AMS_DATABASE_URL` in `.env`.

## Structure

```
ams/
  main.py            the application and its routes
  config.py          settings from environment variables
  database.py        connection, one transaction per request
  events.py          domain events: services report, audit log and notifications listen
  errors.py          broken business rules
  observability.py   JSON logs, metrics, request ids
  security.py        tokens, roles and keys
  tasks.py           background work
  users/  services/  incidents/  actions/  notifications/  audit/  ai/
  integrations/      ServiceNow, chat and webhook: messages are stored first and sent by the worker
  remediation/       carries out approved actions step by step (off by default)
ams_executor/        separate program: the only one that may touch containers
migrations/          database schema, step by step (Alembic)
tests/
```

Most folders have the same four files, similar to a Spring Boot package:

| File | Contains | In Spring |
|---|---|---|
| `models.py` | Database tables | entity |
| `schemas.py` | Data of requests and answers | DTO |
| `service.py` | Business rules | service |
| `router.py` | URLs | controller |

## Test

```bash
uv run pytest          # starts its own PostgreSQL and Redis, needs Docker
uv run ruff check .    # code style
uv run ruff format .
```
