# P5-T02 - PostgreSQL Integration and Database Migrations

## Goal

Store the data of AMS in its own database, with a schema that grows in controlled steps.

## Delivered

- SQLAlchemy models for all tables.
- Alembic migrations, the counterpart of Flyway in ShopSphere.
- A separate PostgreSQL container, `ams-postgres`.

## Tables

| Table | Contains |
|---|---|
| `users` | People who use AMS, with role |
| `services` | Watched systems |
| `health_checks` | Result of every health check |
| `incidents` | Problems and their status |
| `alerts` | Alerts from Prometheus, each belonging to an incident |
| `analyses` | Findings of the AI backend |
| `proposed_actions` | Actions the AI proposes, and the decisions (P6-T08) |
| `notifications` | Messages for users |
| `audit_logs` | Who did what |

## How it works

A model is a class, and its type hints define the columns:

```python
class Service(Base):
    __tablename__ = "services"

    name: Mapped[str] = mapped_column(unique=True)
    health_url: Mapped[str | None]
```

`Base` adds `id` and `created_at` to every table. The ids are UUID version 7. They start with
the time, so newer rows have larger ids, and lists are sorted by id.

**One transaction per request.** `get_session` in `database.py` opens it. It is saved when the
endpoint succeeds and undone when there is an error.

## Changing the schema

```bash
cd ai/ams-api
# 1. change the model, 2. let Alembic write the step, 3. read it, 4. run it
uv run --env-file ../../.env alembic revision --autogenerate -m "add service url" --rev-id 0003
uv run --env-file ../../.env alembic upgrade head
```

Never edit a migration that has already run somewhere. The container runs new migrations by
itself when it starts.

## Decisions

- **Own database server.** AMS has to work especially when the shop's database fails.
- **Statuses are stored as text,** with a list of allowed values in the code.

## Verify

`test_migrations_match_the_models` fails when somebody changes a model and forgets the
migration.

## Out of scope

Backups, and vector search for the knowledge base (Phase 9).
