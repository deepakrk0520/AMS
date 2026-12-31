# P5-T07 - Integration APIs for the AI Backend

## Goal

Give the AI backend of Phase 7 everything it needs to analyse an incident, and nothing more.

## APIs

The key `AMS_AI_API_KEY` goes into the header `X-API-Key`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/ai/incidents` | Active incidents that have no analysis yet |
| GET | `/ai/incidents/{id}/context` | All that AMS knows about one incident |
| POST | `/ai/incidents/{id}/analyses` | Store the result |
| POST | `/ai/incidents/{id}/actions` | Propose an action (added in [P6-T08](P6-T08-human-approval.md)) |

The context contains the incident with its alerts, the service, the last ten health checks, the
timeline, and up to five earlier incidents of the same service with their analyses.

An analysis follows the structure in
[ai-ams-architecture.md](../architecture/ai-ams-architecture.md):

```json
{
  "model": "name of the language model",
  "summary": "The database is slow",
  "evidence": ["p95 rose to 2 s at 10:00"],
  "possible_causes": [{"cause": "Missing index", "confidence": 0.8}],
  "next_steps": ["Look at the slow queries"]
}
```

`confidence` goes from 0 to 1. People see the analysis in `GET /incidents/{id}` and get a
notification.

## Security

The AI is treated as a visitor with few rights: it can read incidents, add analyses and propose actions. It cannot
change a status, see users, or restart anything. Its entries carry the name `ai` in the audit log.

## Decisions

- **The AI backend asks; AMS does not call it.** AMS keeps working when the AI is not running.
- **Logs, metrics and traces are not part of the context.** The AI backend can read them directly
  from Loki, Prometheus and Tempo (see [observability.md](../architecture/observability.md)).

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_ai.py
```

## Out of scope

The analysis itself (Phase 7 and 8), and the rules for risky actions (Phase 12).

## Later changes

Phase 8 added `POST /ai/incidents/{id}/investigation`, which stores an analysis together with its actions, and
`earlier_decisions` in the context ([P8-T03](P8-T03-investigation-workflow.md)).

Phase 9 added `GET /ai/incidents/finished` and the field `sources` of an analysis
([P9-T08](P9-T08-context-aware-diagnosis.md)).

Phase 12 added `warnings` to analyses and `kind` to actions. AMS now decides about the risk itself ([P12-T06](P12-T06-risk-scoring.md)).
