# ams-agents

The AI backend of AMS: Python 3.15, FastAPI and the OpenAI API. It looks for new incidents in AMS,
asks a language model for the cause, and stores the answer in AMS. The agents of Phase 8 will be added
here.

## Run

**Every analysis costs money** at OpenAI, so the service has its own Docker profile. Put an
`OPENAI_API_KEY` into the root `.env` ([create one](https://platform.openai.com/api-keys)). The AMS
secrets from [P5-T10](../../docs/tickets/P5-T10-testing-docs-docker.md) must be there, too. Then, from
the repository root:

```bash
docker compose --profile ams --profile ai up -d --build
docker compose logs -f ams-ai
```

For development:

```bash
cd ai/ams-agents
uv sync
uv run --env-file ../../.env uvicorn --factory ams_ai.app:production_app --port 8001 --reload
```

## Test

```bash
uv run pytest          # needs no key and costs nothing
uv run ruff check .
```

## Metrics

`/metrics` offers `ams_ai_questions_total`, `ams_ai_tokens_total`, `ams_ai_cost_usd_total` and
`ams_ai_question_seconds`. Prometheus reads them.

## Structure

```
ams_ai/
  domain.py       the core: what an analysis is, and the ports to the outside
  analyzer.py     the use case: read, ask, store
  watcher.py      looks for new incidents
  decorators.py   circuit breaker, daily budget, metrics
  adapters/       the connections to OpenAI and AMS
  api.py          the HTTP side
  app.py          creates and connects the parts
  config.py       settings from environment variables
  logs.py         one JSON object per log line
  prompts/        instructions for the model, as text
tests/
```
