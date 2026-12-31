# P13-T01 - Root Cause Analysis Engine

## Goal

An alert names a symptom. The cause is often somewhere else. AMS should point to it before anybody restarts the wrong service.

## Two halves

| Half | Done by | Answers |
|---|---|---|
| Facts | Rules in `ams/incidents/rca.py` | What else happened at the same time? Does our service depend on it? |
| Explanation | The diagnosis agent | How did one lead to the other? |

The rules are exact, free and always the same. The agent understands logs and texts. Neither replaces the other, and the rules also work without an AI backend.

## Suspects

Each service has a list `depends_on`. The graph is followed through all levels, and circles are allowed.

A suspect is an incident of another service that began at most 30 minutes before ours, or up to 5 minutes later. The 5 minutes exist because alerts have different waiting times. Dependencies come first, then the earliest.

```
shopsphere-api depends on postgres

09:58  postgres        DiskFull       <- first suspect: a dependency, 2 minutes earlier
09:50  payments        Slow           <- second suspect: earlier, but no dependency
10:00  shopsphere-api  HighErrorRate
```

## The causal chain

The diagnosis has the new field `causal_chain`: from the root cause to what users notice, one step per line. A chain with a gap shows quickly that a cause is only a guess.

## Alternatives

| Alternative | Why not |
|---|---|
| Dependencies from the traces in Tempo | Always current, but it needs a service graph and finds nothing for services without traces. A good next step |
| Statistics over all metrics | Finds many things that only happen together by chance |
| Only the language model | It cannot see other incidents, and its answer cannot be tested |

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "suspect or circle or chain"
```

`GET /api/v1/incidents/{id}/root-cause` shows the same as the tab "AI diagnosis".

## Known limits

- Somebody has to enter the dependencies (page of the service). AMS starts with none.
- Two things at the same time are a hint, not a proof. That is why they are called suspects.
