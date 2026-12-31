# P13-T02 - Failure Pattern Identification

## Goal

Notice problems that come back. The tenth restart is not a solution.

## Two views

| View | Question | Where |
|---|---|---|
| One incident | Has this service had the same alert before, when, and how long did it take? | Tab "AI diagnosis", and facts for the agents |
| All services | Which alerts come back most often in 90 days? | Page "Remediation" |

An incident is similar if the service is the same and at least one alert has the same name. This is simple and easy to explain. Texts are compared elsewhere: the knowledge base finds similar incidents by meaning
([P9-T08](P9-T08-context-aware-diagnosis.md)).

The agents are told to ask what earlier repairs did not solve.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "come_back"
```

## Known limits

- An alert with a new name starts from zero.
- Patterns in time, for example "every Monday", are not recognised.
- After 90 days, old incidents no longer count.
