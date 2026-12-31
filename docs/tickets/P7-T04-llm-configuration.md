# P7-T04 - LLM Configuration and Model Management

## Goal

Choose the model without changing code, and know what it costs.

## Settings in `.env`

| Variable | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | none | Required |
| `AI_MODEL` | `gpt-6.2-sol` | See below |
| `AI_REASONING_EFFORT` | `medium` | How long the model thinks: `low`, `medium`, `high`, `xhigh`, `max` |
| `AI_DAILY_BUDGET_USD` | `2` | No more questions once this is spent. Starts again at midnight UTC |

After a change, run `docker compose --profile ams --profile ai up -d`.

## Models

| Model | Input | Output | One analysis, roughly |
|---|---|---|---|
| `gpt-6-luna` | $0.10 | $0.50 | $0.002 |
| `gpt-6.2-sol` | $2 | $10 | $0.03 |
| `gpt-6.3-astra` | $8 | $40 | $0.12 |

Prices are for one million tokens, from
[OpenAI's price list](https://developers.openai.com/api/docs/pricing) on 31 December 2026. The last
column is an estimate for 3,000 tokens of input and 2,500 of output, not a measurement. The log shows
the real numbers.

## How it works

- `adapters/openai_prices.py` lists the allowed models with their prices. A name that is not in the list stops the
  service at the start, instead of failing at the first incident.
- One answer may have at most 16,000 tokens (`AI_MAX_OUTPUT_TOKENS`), thinking included. That also
  limits the cost: to about $0.16 for an answer with the default model.
- `DailyBudget` adds up the cost of every answer, also of unusable ones. The question that crosses the
  limit is still answered, so the real total can be slightly higher.
- Prometheus has the cost as `ams_ai_cost_usd_total`.
- Each analysis in AMS names the model and the prompt that made it.

## Decisions

- **`gpt-6.2-sol` as default.** OpenAI recommends it as the balance of quality and price.

## Known limits

- The costs are estimates from the price list. Set a hard limit in the OpenAI dashboard as well.
- The prices are written in the code and have to be updated by hand.
- With `docker compose`, `AI_MAX_OUTPUT_TOKENS` and `AI_WAIT_SECONDS` must first be added to
  `docker-compose.yml` to have an effect.

## Later changes

Phase 8 replaced the single question by three agents. All of them share the settings and the daily budget. An
investigation asks the model about 5 to 15 times.

Phase 15 stores the costs in PostgreSQL, so the budget survives a restart ([P15-T09](P15-T09-cost-monitoring.md)).
