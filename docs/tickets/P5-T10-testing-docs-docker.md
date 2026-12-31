# P5-T10 - Testing, API Documentation and Docker Integration

## Goal

AMS is tested, documented, and starts with one command.

## Start

Add three secrets to `.env`, each created with `openssl rand -hex 32`:

```bash
AMS_JWT_SECRET=
AMS_ALERT_WEBHOOK_TOKEN=
AMS_AI_API_KEY=
```

```bash
docker compose --profile ams up -d --build
docker compose exec ams-api python -m ams.create_admin you@example.com "Your Name"
```

Add `--profile app` to start the shop as well.

| Address | What |
|---|---|
| http://localhost:8000/docs | API, can be tried out in the browser |
| http://localhost:9093 | Alertmanager |

| Container | Task |
|---|---|
| `ams-api` | The API; runs new migrations at start |
| `ams-worker` | Background work |
| `ams-postgres`, `ams-redis` | Their data |
| `alertmanager` | Brings alerts from Prometheus |

All ports are open to this computer only.

## API documentation

FastAPI creates it from the code, so it is always up to date. "Authorize" at `/docs` signs you in;
the field `username` takes the email address. A short overview is in
[ams-api.md](../api/ams-api.md).

## Tests

```bash
cd ai/ams-api
uv run pytest
```

**The tests** call the real API with a real PostgreSQL and Redis. The tests start both in throwaway
containers and never touch the development database. They cover:

| File | Tests |
|---|---|
| `test_users.py` | Login, tokens, roles |
| `test_services.py` | Services, health checks |
| `test_incidents.py` | Life of an incident |
| `test_alerts.py` | Alerts, repetitions, simultaneous alerts |
| `test_ai.py` | API of the AI backend |
| `test_audit_and_notifications.py` | Audit log, notifications |
| `test_actions.py` | Proposed actions (P6-T08) |
| `test_tasks.py` | Background work |
| `test_app.py` | Health, migrations, documentation |

**The infrastructure test** (P4-T08) now includes AMS. It causes a payment outage and stops the
shop's Redis, waits for both incidents in AMS, repairs the shop, and waits until they are resolved.

## Jenkins

The new stage "AMS Tests" builds a test image and runs the tests in it, so the agent needs no
Python. Its commands were tried by hand; the pipeline itself has not been run.

## Known limits

- AMS writes plain text logs. Loki collects them (`{service="ams-api"}`), but without fields.
- AMS does not publish its own metrics or traces yet.
- Local development only: no HTTPS.
