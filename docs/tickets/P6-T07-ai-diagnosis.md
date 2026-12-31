# P6-T07 - AI Diagnosis and Recommendation View

## Goal

Show what the AI found out about an incident, in a way that lets people judge it.

## Where the analyses come from

Analyses come from the AI backend of Phase 7 ([P7-T07](P7-T07-ams-integration.md)). If it is not
running, the tab says "No analysis yet".

## Delivered

The tab "AI diagnosis" of an incident shows for each analysis:

- a summary, the name of the model, and the time;
- possible causes, the most likely first, with the confidence as a bar and in percent;
- the evidence;
- recommended next steps.

A note above reminds the reader that the AI can be wrong.

## Try it

Send an analysis by hand, in the role of the AI backend. Take the incident's id from its address in the
browser:

```bash
curl -X POST http://localhost:8000/api/v1/ai/incidents/<id>/analyses \
  -H "X-API-Key: <AMS_AI_API_KEY from .env>" -H "Content-Type: application/json" \
  -d '{"model": "by hand", "summary": "Redis was stopped", "evidence": ["The alert RedisDown"],
       "possible_causes": [{"cause": "Somebody stopped the container", "confidence": 0.9}],
       "next_steps": ["Start Redis again"]}'
```

## Decisions

- **The AI's text is shown as plain text, never as HTML.** Its input includes logs, which may contain
  text from strangers.
- **All analyses stay visible,** the newest first.

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/incidents.test.jsx -t diagnosis
```

## Out of scope

The analysis itself (Phases 7 and 8), and rating an analysis.

## Later changes

Since Phase 9, the list "Knowledge used" shows which runbooks and earlier incidents the AI has used.

Phase 13 added suspects, history and the causal chain ([P13-T01](P13-T01-root-cause-analysis.md)).
