# ams-agents

The AI backend of AMS: Python 3.15, FastAPI, LangChain, LangGraph and the OpenAI API. Agents investigate each new
incident: three specialists collect evidence in logs, metrics and the database at the same time, a lead looks for the cause, and
a planner decides what to propose. The result
goes to AMS, where a person approves or rejects the proposed actions. A knowledge base with runbooks and earlier
incidents helps them (RAG).

```
                  +-> logs -----+
load -> recall ---+-> metrics --+-> diagnose -> recall_solutions -> plan -> report
                  +-> database -+      |
                        ^              |
                        +-- not sure --+
```

## Run

**Every investigation costs money** at OpenAI, so the service has its own Docker profile. Put an
`OPENAI_API_KEY` into the root `.env` ([create one](https://platform.openai.com/api-keys)). The AMS
secrets from [P5-T10](../../docs/tickets/P5-T10-testing-docs-docker.md) and `AMS_MCP_API_KEY` must be there, too.
Then, from the repository root:

```bash
docker compose --profile ams --profile ai up -d --build
docker compose logs -f ams-ai
```

For development:

```bash
docker compose --profile ai up -d ams-ai-postgres ams-mcp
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
`ams_ai_question_seconds`. The MCP server offers `ams_mcp_tool_calls_total` and `ams_mcp_tool_seconds`.

## Evaluate

Measures the quality of the answers with incidents whose cause is known. **This asks the real model and costs money:**

```bash
uv run --env-file ../../.env python -m evals.run           # the agents
uv run python -m evals.security                           # the guardrails, free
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
    tools.py        which specialist has which tool
    middleware.py   circuit breaker, daily budget, and the second model
  knowledge/        sources, cutting, updating and reranking of the knowledge base
  tracing.py        spans for agents, questions and tools
  metrics.py        log line and metrics for each question to OpenAI
  adapters/         the connections to OpenAI, AMS, the MCP server and PostgreSQL
  guardrails/       checks around the model: redaction, attacks, answers
  prompts/          instructions for the agents, as text
  api.py            the HTTP side
  app.py            creates and connects the parts
  config.py         settings from environment variables
ams_mcp/            the MCP server: read-only tools for logs, metrics and the shop's database
ams_common/         logs and the export of traces, used by both
runbooks/           what to do about each alert
evals/              cases with known causes, and graders
tests/
```
