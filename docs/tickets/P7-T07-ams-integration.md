# P7-T07 - AI Service Integration with AMS

## Goal

A new incident gets its analysis without anybody asking for it.

## How it works

`watcher.py` repeats every 15 seconds:

1. Ask AMS for active incidents without an analysis (`GET /ai/incidents`).
2. Skip those younger than one minute. More alerts often follow the first, and the analysis should
   know them.
3. For each of the others: read the context, ask the model, store the analysis.

AMS then notifies the operators, and the tab "AI diagnosis" shows the result (P6-T07).

| Situation | What happens |
|---|---|
| The model gives an unusable answer | Up to three attempts for this incident, then the watcher gives up. The others continue |
| OpenAI cannot be reached, or the budget is spent | The round ends. This does not count as an attempt, so incidents wait until it works again |
| AMS cannot be reached | It simply asks again 15 seconds later |
| The incident ends within the first minute | No analysis, no cost |
| Somebody wants a new analysis | `POST /api/v1/incidents/{id}/analyses` |

## Design patterns

| Pattern | Where | Alternative and trade-off |
|---|---|---|
| Polling Consumer | `watcher.py` | AMS could send events through a queue: faster, but one more system, and events can get lost or arrive twice. With polling, the list of waiting incidents in AMS **is** the queue. It costs up to 15 seconds of delay |
| Adapter | `adapters/ams_client.py` | See [P7-T03](P7-T03-openai-integration.md) |

## Try it

Start everything, then cause a failure (P4-T07):

```bash
docker compose --profile app --profile ams --profile ai up -d --build
node --env-file=.env scripts/simulate.mjs traffic 5
node --env-file=.env scripts/simulate.mjs fault PAYMENT_OUTAGE 300   # second terminal
```

After about four minutes the incident has an analysis at http://localhost:8089.

To analyse one incident again, take its id from the address in the browser:

```bash
curl -X POST http://localhost:8001/api/v1/incidents/<id>/analyses -H "X-API-Key: <AMS_AI_API_KEY from .env>"
```

## Decisions

- **The service asks AMS regularly; AMS does not call it.** This was decided in P5-T07. Nothing gets
  lost when the AI backend is off: it finds the waiting incidents when it starts again.
- **One analysis after the other.** It is simple, and avoids a burst of costs.

## Known limits

- An analysis is made once. It does not change when the incident develops further.
- The model sees alerts, health checks and history, but no logs, metrics or traces. Reading those is
  work for the agents of Phase 8.
- Run only one `ams-ai`. Two would analyse everything twice.

## Later changes

Phase 8 replaced the single question by three agents. The watcher starts an investigation
([P8-T03](P8-T03-investigation-workflow.md)) instead of one question. After an outage it goes on where it stopped.
