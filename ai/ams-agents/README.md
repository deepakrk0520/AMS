# ams-agents

The AI backend of AMS: Python 3.15, FastAPI, LangChain, LangGraph and the OpenAI API. Three agents investigate each new
incident: one collects evidence in Prometheus and Loki, one looks for the cause, and one plans what to do. The result
goes to AMS, where a person approves or rejects the proposed actions. A knowledge base with runbooks and earlier
incidents helps them (RAG).

```
load -> recall -> collect_evidence -> diagnose -> recall_solutions -> plan -> report
                        ^                |
                        +--- not sure ---+
```

## Run

**Every investigation costs money** at OpenAI, so the service has its own Docker profile. Put an
`OPENAI_API_KEY` into the root `.env` ([create one](https://platform.openai.com/api-keys)). The AMS
secrets from [P5-T10](../../docs/tickets/P5-T10-testing-docs-docker.md) must be there, too. Then, from
the repository root:

```bash
docker compose --profile ams --profile ai up -d --build
docker compose logs -f ams-ai
```

For development:

```bash
docker compose --profile ai up -d ams-ai-postgres
cd ai/ams-agents
uv sync
uv run --env-file ../../.env uvicorn --factory ams_ai.app:production_app --port 8001 --reload
```

## Test

```bash
uv run pytest          # needs Docker, but no key, and costs nothing
uv run ruff check .
```

## Metrics

`/metrics` offers `ams_ai_questions_total`, `ams_ai_tokens_total`, `ams_ai_cost_usd_total` and
`ams_ai_question_seconds`. Prometheus reads them.

## Evaluate

Measures the quality of the answers with incidents whose cause is known. **This asks the real model and costs money:**

```bash
uv run --env-file ../../.env python -m evals.run           # the agents
uv run --env-file ../../.env python -m evals.retrieval     # only the search, less than one cent
```

## Structure

```
ams_ai/
  domain.py         answers of the agents, ports to the outside, errors
  workflow.py       the investigation as a graph
  investigator.py   the use case: start, resume, clean up
  watcher.py        looks for new incidents
  agents/
    agent.py        how an agent is built
    tools.py        what the evidence agent can do
    middleware.py   circuit breaker and daily budget
  knowledge/        sources, cutting and updating of the knowledge base
  metrics.py        log line and metrics for each question to OpenAI
  adapters/         the connections to OpenAI, AMS, Prometheus, Loki and PostgreSQL
  prompts/          instructions for the agents, as text
  api.py            the HTTP side
  app.py            creates and connects the parts
  config.py         settings from environment variables
  logs.py           one JSON object per log line
runbooks/           what to do about each alert
evals/              cases with known causes, and graders
tests/
```
