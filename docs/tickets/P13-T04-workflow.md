# P13-T04 - Remediation Workflow Orchestration

## The states

```
QUEUED --> RUNNING --> VERIFYING --> SUCCEEDED
  |           |            |
  v           v            +--> ROLLING_BACK --> ROLLED_BACK
ABORTED    ABORTED         |          |
                           +--> FAILED <-- could not be taken back
```

| State | Meaning |
|---|---|
| ABORTED | Nothing was changed |
| SUCCEEDED | The container is healthy, and the alerts have ended |
| ROLLED_BACK | It did not help, and everything is as before |
| FAILED | It did not help, and a person has to look |

## How it works

The worker looks every 5 seconds and moves each remediation one step (`ams/remediation/runner.py`). Each step is saved in PostgreSQL. This is a **Saga**: several steps in different systems, without one common transaction, and
with a way back.

## At most once

Restarting twice can be worse than not restarting. So `RUNNING` is saved **before** the request to the executor.

| Failure | What happens |
|---|---|
| The worker stops in the middle | After 2 minutes only the check begins. Nothing is repeated |
| The answer of the executor is lost | We do not know whether it has happened. The check finds out |
| Two workers | `FOR UPDATE SKIP LOCKED`: only one gets the row |
| The executor does not answer before the start | Tried again for 5 minutes, then ABORTED |

Taking back is different: setting an old value twice does no harm, so that is repeated.

## Alternatives

| Alternative | Why not |
|---|---|
| Temporal or another workflow engine | Right for many long workflows. Here it would be one more system for one workflow |
| LangGraph, like the agents | The AI backend must not be able to change anything |
| One long Celery task | It would be lost with the worker, and would block it for 10 minutes |

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "crash or lost"
```
