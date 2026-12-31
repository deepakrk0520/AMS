# P12-T05 - Tool Allowlist and Access Control

## Goal

An agent can only do what we have allowed explicitly.

## Four conditions for a tool

`McpTools.is_allowed` checks them each time:

1. Its name is on the list `MCP_TOOLS`. A new tool on the server is not used by itself.
2. The server declares it as read-only.
3. Its description contains no orders to an AI. The model reads descriptions, too, so a changed server could use them for an attack (*tool poisoning*).
4. It belongs to the evidence agent. The other agents have no tools at all.

## What the tools can reach

| Limit | Where |
|---|---|
| The database user of the tools can only read a few views without customer data | [Phase 10](../adr/ADR-010-mcp.md) |
| No SQL from the model, only fixed questions | `ams_mcp/tools/database.py` |
| **New:** the logs of AMS and of the agents are hidden | `ams_mcp/adapters/loki.py` |
| At most 12 calls | `agents/agent.py` |

The logs of AMS are hidden because an agent would otherwise read what other agents have written, and an attack could spread from one incident to the next.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_guardrails.py tests/test_mcp.py
```

## Known limits

- "Read-only" is what the server says about itself. The real guarantee is the rights of its database user.
- The agent may ask Prometheus anything. Metrics contain no personal data.
