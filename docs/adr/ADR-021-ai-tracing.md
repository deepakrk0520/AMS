# ADR-021: Traces of the Agents with OpenTelemetry

## Status

Accepted

## Context

The metrics say how many tokens an agent uses on average. They do not say why **this** investigation went wrong: what the model was asked, what a tool answered, and what it made of it. Until now, only the evaluation could show that.

The shop already sends its traces to Tempo, and Grafana shows them.

## Decision

- The AI backend and the MCP server send OpenTelemetry spans to the same Tempo.
- The names of the spans follow OpenTelemetry's [conventions for generative AI](https://github.com/open-telemetry/semantic-conventions-genai).
- We create the spans ourselves, in `ams_ai/tracing.py`. It is one file.
- Prompts and answers are in the spans only if `AI_TRACE_CONTENT` is `true`. They are always redacted first.

## Alternatives

| Alternative | Why not |
|---|---|
| LangSmith | Made for LangChain and very comfortable. But incidents and logs would go to another company, and it is free only for small use ([ADR-015](ADR-015-evaluation.md)) |
| Langfuse, self-hosted | Free and has more comfort for prompts. But it needs several more containers, and a second place to look at |
| A library that adds the spans automatically | Less code. But it records the request before our redaction, and it does not know our costs |
| Only logs | They have no tree. With three agents at the same time, nobody can read them |

## Consequences

- The conventions are still in development. Names can change, and then `tracing.py` and a dashboard have to follow.
- There is no page for comparing prompts or for marking good answers. The [evaluation](ADR-015-evaluation.md) does that job.
- Whole conversations need space. Tempo deletes them after 7 days.

More: [P20-T03](../tickets/P20-T03-ai-tracing.md)
