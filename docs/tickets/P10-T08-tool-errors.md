# P10-T08 - MCP Tool Execution and Error Handling

## Goal

Tools fail most often exactly when they are needed. The agents should cope with that.

## Who gets to know what?

| Problem | The agent reads | The investigation |
|---|---|---|
| Wrong query | What is wrong | Goes on, the agent corrects it |
| Loki, Prometheus or the database is down | "Go on without it" | Goes on. "The database does not answer" is a finding, too |
| A bug in a tool | Only that the tool failed | Goes on. The details are in the log of the server |
| A tool takes longer than 20 seconds | "Go on without them" | Goes on |
| The MCP server is down **at the beginning** | Nothing | Waits, and the watcher tries again. A diagnosis without evidence would be guessing |

## Limits

12 calls for each task, 20 seconds for each call, 20,000 characters for each answer. The client checks the length although the server has limits too, because a client
should not rely on them.

## No automatic retries

The agent decides whether a second attempt is worth one of its 12 calls. Automatic retries would only put more load on a system that already has problems.

## What can be seen

| Where | What |
|---|---|
| Metrics | `ams_mcp_tool_calls_total` with tool and outcome, `ams_mcp_tool_seconds` |
| Log of `ams-mcp` | One line for each call, with its arguments. So it can be checked later what an agent asked |

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_mcp.py
```
