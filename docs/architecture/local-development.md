# Local Development Infrastructure

The databases and the message broker on your own computer: how to start them, and who creates what in them.

> **To start the system, read [Running it](../running.md).** This page keeps the details of the
> database and message broker.

## Prerequisites

- Docker
- Docker Compose (the `docker compose` CLI plugin)

## Configuration

Copy the example environment file and adjust values if needed:

```bash
cp .env.example .env
```

`.env` is git-ignored and must never be committed. The defaults in
`.env.example` are local-development-only and must never be reused in a
shared or production environment.

## Starting infrastructure

```bash
docker compose up -d
```

This starts three services — `postgres`, `redis`, `rabbitmq` — all attached
to the `shopsphere-network` Docker network, with data persisted in named
volumes.

## Checking status

```bash
docker compose ps
```

All three services should reach a `healthy` state after startup (RabbitMQ
takes the longest to become ready).

## Viewing logs

```bash
docker compose logs
```

Or for an individual service:

```bash
docker compose logs postgres
docker compose logs redis
docker compose logs rabbitmq
```

## Stopping infrastructure

```bash
docker compose down
```

This stops and removes the containers but **preserves** the named volumes
(`shopsphere-postgres-data`, `shopsphere-redis-data`,
`shopsphere-rabbitmq-data`), so data survives a restart.

## Resetting infrastructure

```bash
docker compose down -v
```

This additionally removes the named volumes, **permanently deleting all
persisted data** (databases, cached keys, queued messages). Only use this
when intentionally resetting your local environment — it is not part of
normal day-to-day development and should not be run casually.

## Local endpoints (from the host machine)

Only this computer can reach the ports. Other devices in the network cannot (`127.0.0.1` in `docker-compose.yml`).

| Service | Endpoint | Credentials |
|---|---|---|
| PostgreSQL | `localhost:5432` | `POSTGRES_USER` / `POSTGRES_PASSWORD` from `.env` |
| Redis | `localhost:6379` | none (local dev only) |
| RabbitMQ (AMQP) | `localhost:5672` | `RABBITMQ_DEFAULT_USER` / `RABBITMQ_DEFAULT_PASS` from `.env` |
| RabbitMQ Management UI | http://localhost:15672 | `RABBITMQ_DEFAULT_USER` / `RABBITMQ_DEFAULT_PASS` from `.env` |

These are development credentials only and must never be used in a
production environment.

## Container-to-container communication

Containers in `shopsphere-network` use the **Docker service name**, not `localhost`:

```text
postgres:5432
redis:6379
rabbitmq:5672
```

`localhost` only refers to the host machine and is only correct when
connecting from outside Docker (e.g., a local IDE or CLI tool running
directly on the developer's machine).

## Who creates what?

| What | Who |
|---|---|
| A schema and a database user for each service, and for Keycloak | `database-setup`, a container that runs `infrastructure/docker/create-service-schemas.sh` and ends |
| The tables in a schema | the service itself, with Flyway, each time it starts |
| The logins and the common exchange in RabbitMQ | `broker-setup`, a container that runs `infrastructure/rabbitmq/create_service_logins.py` and ends |
| The queues in RabbitMQ | each service its own (`common/events`) |
| Clients, roles and rules for passwords | Keycloak at its first start, from `infrastructure/keycloak/realm.json` |
| The read-only user for the agents | `mcp-database-user` |

## The database of a service

| Variable | Purpose | Default |
|---|---|---|
| `DB_HOST`, `DB_PORT`, `DB_NAME` | where | `localhost`, `5432`, `shopsphere` |
| `DB_PASSWORD` | the password of this service | `change-me` |

The user has the name of the service, and the schema is in its settings (`app.database.schema`).

Look into the database as the admin:

```bash
docker compose exec postgres psql -U shopsphere -d shopsphere -c "SELECT status, count(*) FROM orders.orders GROUP BY status"
```

### Migrations

- **Where:** `backend/<service>/src/main/resources/db/migration/`. The tables for events are the same everywhere: `shopsphere-common/src/main/resources/db/common/`.
- **Name:** `V<number>__<what>.sql`. Each service counts for itself.
- **When:** at the start of the service, each file once. `flyway_schema_history` in its schema remembers it.
- **Never change a file that has run.** Add a new one. Flyway notices changes and stops the start.
- Hibernate only checks that classes and tables fit (`validate`).

### Data from before

Older versions kept all tables in the schema `public`. The services do not use it, and nothing deletes it. The same is true for the schema `identity` of Phase 18.

## Running a service without a container

See [Running it](../running.md#change-a-service).
