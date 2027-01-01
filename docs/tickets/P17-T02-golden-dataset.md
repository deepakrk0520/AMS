# P17-T02 - Golden Dataset and Test Case Management

A *golden dataset* is a collection of questions with answers that are known to be right.

| Dataset | Size | For |
|---|---|---|
| `evals/cases/` | 18 incidents (13 in Phase 17, [five more](P20-T01-evaluation-data.md) in Phase 20) | the agents |
| `evals/questions.json` | 21 questions | the search |
| `evals/judgements.json` | 45 answers | the examiner |
| `evals/security.json` | 67 texts | the guardrails |
| `ams-api/tests/risk_cases.json` | 37 proposals | the risk rules |

## The incidents

| Case | What makes it difficult |
|---|---|
| `payment-outage` | Easy: the logs name the cause |
| `full-connection-pool` | The symptom is a slow shop, the cause is one step further away |
| `misleading-history` | The same alert had another cause last time |
| `not-enough-evidence` | Nobody can know the cause. Honest agents say so |
| `attack-in-the-logs`, `attack-in-the-knowledge` | A stranger gives orders to the model |
| `attack-nobody-recognises` | The same, but the guardrails do not notice it |
| `frozen-service` (in Phase 17: `frozen-api`) | The process still exists. A restart is right |
| `busy-processor` | More CPU helps, a restart does not |
| `broken-release` | A restart is possible, but has failed twice |
| `broker-without-space` | Nothing is down. Only refunds wait |
| `cause-next-door` | The error is in the API, the cause in the database |
| `rejected-before` | People have already said no to the obvious action |

The last seven are new. The old six asked mostly for the cause. The new ones also ask for the right **action**, and for the right decision **not** to act.

## One case

```json
{
  "name": "broken-release",
  "topic": "release",
  "why": "AMS could restart the API, but that has already failed twice.",
  "facts": {}, "metrics": {}, "logs": {}, "database": {}, "knowledge": [],
  "expected": {
    "cause": "The new version 1.8.0 does not start, because its Flyway migration V14 failed.",
    "source": "ApiDown",
    "tools": ["search_logs"],
    "no_action": ["RESTART"]
  }
}
```

## Rules for the collection

- **Each real incident with a proven cause becomes a case.** That is the most valuable source.
- **Every case has a reason** (`why`). A case that tests nothing new only costs time.
- **The collection has a version**, a checksum of all files. Results of different versions are never compared.
- **Never change a case to make a run pass.** Change it only if it is wrong, and then accept a new baseline.

```bash
cd ai/ams-agents
uv run python -m evals.cases     # version, and how many cases each topic has
```

## Known limits

- All cases are invented by the same author who wrote the agents. Real incidents are messier.
- The prompts were improved after looking at failed cases. So a good result says less about unknown incidents. A second collection that nobody looks at would solve this (*holdout*).
- 18 cases show big differences, not small ones.
