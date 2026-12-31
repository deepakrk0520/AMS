# P15-T09 - Cost and Token Usage Monitoring

## What was missing

Prometheus already had the costs as counters. But a counter starts at zero after a restart, and so did the daily budget: somebody who restarted the service gave the agents another two dollars. Nobody could say either what a single incident had cost.

## Now

Each answer of the model is written into the table `model_usage` of the AI database, one row per day, incident, agent and model.

| Who asks | How |
|---|---|
| The daily budget | Sum of today, before each question. A restart changes nothing |
| A person | `GET /api/v1/usage`: 30 days, each agent, the ten most expensive incidents |
| Prometheus | `ams_ai_spent_today_usd`, read from the table |
| Grafana | Dashboard **AMS AI Costs** |

**Two new alerts**, each with a [runbook](../../ai/ams-agents/runbooks):

| Alert | When | Why |
|---|---|---|
| `AiBudgetAlmostSpent` | 80 % of the day's budget | At 100 % the agents stop, and new incidents wait |
| `AiAnswersUnusable` | More than 20 % of the answers in one hour | They have to be paid, but nobody gets an analysis |

## Decisions

- **PostgreSQL and not only Prometheus.** Money needs exact numbers that do not disappear after 15 days. Prometheus is good for curves and alerts, but `increase()` estimates.
- **The incident is not a label in Prometheus.** Each new incident would create new time series for ever (*cardinality*).
- **A context variable carries the number of the incident.** Otherwise every agent would need one more argument that it does not use itself.
- **The port `Ledger` has two adapters:** PostgreSQL, and a list in memory for tests and evaluations.

## Known limits

- Only estimates: price list times tokens. The bill of OpenAI is what counts. Input that OpenAI has cached is cheaper, so the real costs are lower.
- The costs of embeddings are missing. They are below one cent per day with this amount of text.
- Two investigations at the same moment can both ask while the budget is almost spent. It is then exceeded by one question each.

## Verify

```bash
cd ai/ams-agents && uv run pytest tests/test_ledger.py tests/test_middleware.py
curl -H "X-API-Key: $AMS_AI_API_KEY" localhost:8001/api/v1/usage
```
