# P6-T10 - Frontend Integration and Testing

## Goal

The AMS pages, API, database and alerts work together, and stay that way.

## Start

```bash
docker compose --profile ams up -d --build
docker compose exec ams-api python -m ams.create_admin you@example.com "Your Name"   # only once
```

Open http://localhost:8089. The port is `AMS_WEB_PORT`. The secrets AMS needs in `.env` are listed in
[P5-T10](P5-T10-testing-docs-docker.md).

To see an incident appear, start the shop as well and cause a failure (P4-T07):

```bash
docker compose --profile app --profile ams up -d --build
node --env-file=.env scripts/simulate.mjs traffic 5
node --env-file=.env scripts/simulate.mjs fault PAYMENT_OUTAGE 180   # second terminal
```

## Tests

| Command | Tests |
|---|---|
| `npm test` in `frontend/ams-web` | 30 tests: whole pages, with a simulated API |
| `uv run pytest` in `ai/ams-api` | 58 tests: the API with a real database |
| `node --test tests/infrastructure/infrastructure.test.mjs` | Everything in Docker, now with the AMS pages |

The page tests open the complete app and use it as a person would: they look for labels and buttons,
click, and type. Only the API is replaced, by `src/test/server.js`.

## Docker and Jenkins

- `ams-web` is nginx with the built pages, like the web shop. It is reachable from this computer only.
- Jenkins has a new stage, "AMS Frontend", with build and tests. The pipeline itself has not been run.

## Decisions

- **Same Node.js and Vite versions as the web shop,** because Jenkins uses Node.js 20.18.1.

## Known limits

- No automatic test clicks through the pages with the real API. That was checked by hand.
- Local development only: no HTTPS.
