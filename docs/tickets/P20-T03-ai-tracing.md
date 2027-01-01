# P20-T03 - Traces of an Investigation

## Goal

For each investigation you can see who asked what, what the answer was, how long it took and what it cost.

## Look at it

```bash
docker compose --profile ams --profile ai up -d --build
```

Open Grafana (http://localhost:3000), dashboard **AMS AI Traces**, and click a trace id.

```
invoke_workflow investigation
  retrieval knowledge
  invoke_agent collect_logs_v1          <- these three
    chat gpt-6.2-sol                       tokens, cost, prompt, answer
    execute_tool search_logs               arguments, result
      MCP send tools/call search_logs
        tools/call search_logs          <- in the other service, ams-mcp
    chat gpt-6.2-sol
  invoke_agent collect_metrics_v1       <- overlap
  invoke_agent collect_database_v1      <- in time
  invoke_agent diagnose_incident_v5
  invoke_agent plan_resolution_v4
```

| You want to know | Look at |
|---|---|
| Why was the cause wrong? | The span `chat` of `diagnose_incident`: its input are the findings, its output is the answer |
| Did the agent ask the right question? | `execute_tool`: arguments and result |
| Where did the time go? | The length of the bars |
| What did one question cost? | `ams.cost_usd` and `gen_ai.usage...` |
| What does the log say? | *Logs for this span*. Each log line now has a `traceId` |

## How it works

`ams_ai/tracing.py` is two pieces of middleware, `TraceModel` and `TraceTools`, and the agent and the workflow open a span as well. The names come from OpenTelemetry's [conventions for generative AI](https://github.com/open-telemetry/semantic-conventions-genai). There is no name for costs in them, so ours is `ams.cost_usd`.

**The position decides.** `TraceModel` sits behind the redaction, directly in front of the model. So the span shows exactly what the model received, and no personal data. `TraceTools` is the outermost one, so refused calls are visible, too.

**Two services, one trace.** The MCP library sends the id of the trace along. We only had to switch on the export in `ams-mcp`.

**Nothing is sent without an address.** `OTEL_EXPORTER_OTLP_ENDPOINT` and `OTEL_SERVICE_NAME` are standard variables. Without them, in tests for example, a span costs almost nothing.

**Errors without their text.** A span records only the type of an error. Its message can contain a part of the conversation.

## Content of the conversations

The conventions say that prompts and answers must be switched on. In the code `AI_TRACE_CONTENT` is off. `docker-compose.yml` switches it on, because that is the demo on your own computer. In a company I would leave it off, or send those spans to a Tempo with fewer readers.

Tempo normally cuts each value after 2 KB. A conversation is longer, so `tempo.yml` allows 64 KB. The code cuts at 50,000 characters.

## Verify

```bash
cd ai/ams-agents && uv run pytest tests/test_tracing.py
```

The test of the whole system also looks for one trace that goes from the agents into the MCP server.

## Known limits

- Requests to AMS and to the vectors have no spans of their own.
- If the answer has the wrong form, its tokens are in the metrics and the ledger, but not in the span.
- On AWS there is no Tempo, so nothing is exported there.

Decision and alternatives: [ADR-021](../adr/ADR-021-ai-tracing.md)
