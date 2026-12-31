# P10-T04 - ShopSphere MCP Tools

## Goal

Show the agents what the customers notice.

| Tool | Answers |
|---|---|
| `shop_activity` | How many orders and payments of each status, during the incident and in a period of the same length before? |
| `waiting_events` | Which events, such as refunds, have not reached RabbitMQ yet, and for how long? |

## Decisions

- **With a comparison.** "12 failed payments" says little. "12 instead of 0" says a lot, and models are bad at guessing what is normal.
- **Only numbers.** No customers, no addresses, no amounts. What a tool returns goes to the language model.
- **Simulated failures are not mentioned.** Otherwise, the agents would read the answer instead of finding it.

## Views as a contract

The tools do not read the tables of the shop, but three views from its migration `V11__diagnostic_views.sql`. The shop can change its tables as long as
the views keep their columns.

| Alternative | Why not |
|---|---|
| Read the tables directly | Every change in the shop could break the tools, and customer data would be readable |
| Ask the API of the shop | The API is often what is broken when the tools are needed |

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_shop_database.py
```
