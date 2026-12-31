# P8-T04 - Evidence Collection Agent

## Goal

Look at metrics and logs like a person on call would, and write down facts with their source.

## Tools

| Tool | Reads |
|---|---|
| `find_metrics(word)` | Names of metrics in Prometheus |
| `query_metric(promql)` | Values, from 30 minutes before the incident until now |
| `list_containers()` | Names of the containers with logs in Loki |
| `search_logs(container, text)` | The last 30 matching lines, from 10 minutes before the incident |

The model chooses the tool and its arguments. The time span comes from the incident and not from the model.

## Limits

| Limit | Value | What happens |
|---|---|---|
| Tool calls | 12 | Further calls are refused, and the agent answers with what it has |
| Questions to the model | 10 | The attempt ends as "no usable answer" |
| Size of a tool result | 10 series, 30 points, 30 lines of 500 characters | The rest is cut off |

If a query is wrong, the agent reads the error message and can correct it. If Prometheus or Loki is down, the
investigation goes on without it.

## Security

- **All tools only read.** There is no tool that changes something.
- **Logs are now sent to OpenAI.** This is new: Phase 7 sent no logs. Email addresses are replaced automatically.
  Other personal data or secrets in a log line are **not** recognised. More follows in Phase 12.
- Text from the model cannot break out of a log query, because quotation marks are escaped.
- A log line can contain an instruction from an attacker. See [P8-T07](P8-T07-orchestration.md).

## Decisions

- **A port `Telemetry` for the tools.** The evaluation ([P8-T09](P8-T09-agent-evaluation.md)) replaces it by recorded data.
- **Python functions, not MCP.** Phase 10 will offer such tools through MCP servers.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_agents.py
```

## Known limits

- Traces in Tempo are not read.

## Later changes

Since Phase 10, the tools of the evidence agent come from an MCP server ([P10-T01](P10-T01-mcp-architecture.md)).

Since Phase 12, secrets and most personal data are removed from tool results ([P12-T08](P12-T08-redaction.md)), and suspicious lines are marked ([P12-T03](P12-T03-prompt-injection.md)).
