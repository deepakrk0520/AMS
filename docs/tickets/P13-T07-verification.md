# P13-T07 - Post-Remediation Verification

## Goal

"The command worked" does not mean "the problem is gone". Only the second counts.

## The check

| Condition | Source |
|---|---|
| The container is running, and its health check is fine | Docker, through the executor |
| All alerts of the incident have ended | Alertmanager |

Both must be true. The first check is after 30 seconds, because right after a restart everything looks good for a moment. The last one is after 10 minutes, because Prometheus and Alertmanager need some minutes to notice that a
problem is over.

The same alerts that started the incident end it. So there is no second definition of "healthy" that could disagree.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "carried_out or needs_a_person"
```

## Known limits

- For an incident without alerts, written by a person, only the container is checked.
- An alert can end by itself at the right time. Then AMS believes that it has helped. With more attempts, such mistakes matter less.
- A problem that comes back after an hour counts as a success, and as a new incident. The patterns ([P13-T02](P13-T02-failure-patterns.md)) show it.
