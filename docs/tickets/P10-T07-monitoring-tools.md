# P10-T07 - Service Health and Monitoring Tools

## Goal

See the state of all systems, now and over time.

| Tool | Answers |
|---|---|
| `system_status` (new) | Which systems are up, and which alerts are firing? |
| `find_metrics` | Which metrics are there about "redis"? |
| `query_metric` | How did this value develop? |

## Decisions

- **`system_status` first.** It answers in one call what would otherwise take three or four.
- **PromQL is allowed,** unlike SQL. Prometheus contains measurements only, no customers, and a query cannot change anything.
- **Names are looked up.** Models like to invent names of metrics that sound right. `find_metrics` gives them the real ones.

The health checks of AMS are not a tool, because the agents receive them with every incident.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_agents.py tests/test_mcp.py
```
