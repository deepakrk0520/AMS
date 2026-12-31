# P7-T02 - FastAPI AI Service Foundation

## Goal

A running service with an API, a health check and a container.

## APIs

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/health` | 200 while the watcher runs, otherwise 503. Public |
| GET | `/metrics` | Numbers for Prometheus. Public, but only on this computer |
| POST | `/api/v1/incidents/{id}/analyses` | Analyse an incident now, also a second time |

The last one needs the header `X-API-Key` with the value of `AMS_AI_API_KEY`. The complete
description is at http://localhost:8001/docs.

## How it works

- `create_app` in `app.py` is a **factory**: it builds the application from settings and connections. In
  production it gets real connections, in the tests simulated ones.
- FastAPI runs the function `lifespan` when the service starts. It starts the watcher (P7-T07), which
  then runs in the background next to the API. When the service stops, it ends the watcher and closes
  the connections.
- The log has one JSON object per line. Alloy collects it, so Loki can search the fields.
- The container `ams-ai` belongs to the Compose profile `ai`. Without this profile nothing is sent to
  OpenAI.
- The port is open to this computer only.

## Decisions

- **The health check does not call OpenAI.** It runs every ten seconds, and each call would cost money.
- **It does check the watcher.** Without it the API would still answer, but no incident would be
  analysed.

## Verify

```bash
docker compose --profile ams --profile ai up -d --build
curl http://localhost:8001/api/v1/health
```

If `OPENAI_API_KEY` is missing, the service does not start. `docker compose logs ams-ai` says why.
