# P7-T08 - AI Backend Testing and Error Handling

## Goal

The service works without surprises, and its tests cost nothing.

## Error handling

The adapters translate every foreign error into one of four of our own. The rest of the code knows only
these:

| Error | Example | API | Watcher |
|---|---|---|---|
| `ModelUnavailable` | Timeout, rate limit, wrong key, open breaker, budget spent | 503 | waits, does not count as an attempt |
| `UnusableAnswer` | Cut off, refused, wrong form | 502 | three attempts |
| `AmsUnavailable` | AMS is down | 503 | asks again after 15 seconds |
| `IncidentNotFound` | Wrong id | 404 | counts as a failed attempt |

The answer of the API contains only a short, general sentence. The details are in the log:

```bash
docker compose logs ams-ai
```

## Tests

```bash
cd ai/ams-agents
uv run pytest
```

25 tests on two levels:

| File | Tests | Simulated |
|---|---|---|
| `test_api.py`, `test_openai_model.py` | The whole application, and what is sent to OpenAI | Only the network. The OpenAI library is real |
| `test_decorators.py`, `test_watcher.py` | Breaker, budget, waiting, giving up | The ports, with small stubs |

The clock and the date are parameters of the breaker and the budget, so no test has to wait.

**The infrastructure test** (P4-T08) now includes the AI backend: it causes real failures in the shop
and waits until both incidents have an analysis. A small container, `fake-openai`, plays OpenAI.

**Jenkins** runs the 25 tests in the stage "AMS Tests". The pipeline itself has not been run.

## Known limits

- **No test says whether an analysis is good.** The simulated model always gives the same answer.
  Reading the first real analyses critically is up to people.
- Attempts are counted in memory. After a restart, the watcher tries failed incidents again.

## Later changes

Phase 8 replaced the single question by three agents. See [P8-T10](P8-T10-agent-testing.md) for the current tests.

The settings of the simulated systems are now in `tests/infrastructure/fake-services.yml` ([P11-T08](P11-T08-integration-testing.md)).
