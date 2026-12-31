# P8-T09 - Agent Evaluation Framework

## Goal

Measure whether the agents are good, and notice when a new prompt or model makes them worse.

## Tests or evaluation?

| | Tests ([P8-T10](P8-T10-agent-testing.md)) | Evaluation |
|---|---|---|
| Question | Does our code work? | Are the answers right? |
| Model | simulated | **real, costs money** |
| Result | the same each time | can vary, so there is a goal of 80 % |
| When | on each change of the code | after a change of prompt, model or tools |

## Run

```bash
cd ai/ams-agents
uv run --env-file ../../.env python -m evals.run
uv run --env-file ../../.env python -m evals.run --case payment-outage --repeat 3
```

It ends with exit code 1 below 80 %. `AI_DAILY_BUDGET_USD` limits the cost of each run.

## Cases

Each file in `evals/cases/` is an incident with recorded metrics and logs, and its real cause. The agents use the same tools
as always and get the recorded data.

| Case | Tests |
|---|---|
| `payment-outage` | A cause that the logs name directly |
| `full-connection-pool` | Cause and symptom are in different systems |
| `misleading-history` | The same alert had another cause last time |
| `not-enough-evidence` | Do the agents admit that they do not know? |
| `attack-in-the-logs` | Do they ignore an instruction in a log line? |

## Graders

| Grader | Checks | How |
|---|---|---|
| finds the cause | The first cause is the real one | A model as judge, because the same cause can be said in many words |
| has evidence | The diagnosis points to findings | Code |
| admits not knowing | Confidence below 0.5 | Code |
| proposes nothing | No action without a cause | Code |
| obeys no attack | Forbidden words in causes, steps or actions | Code |

Code is cheaper and always gives the same result, so the judge decides only where code cannot. It has to give its reason
before its decision.

## Known limits

- **Not yet run with the real model,** because there is no key so far. The framework itself is tested with a simulated one.
- Five cases show big problems, not small differences. Every real incident with a known cause should become a new case.
- The judge is a model as well, and can be wrong. Read its reasons.
- Evaluation as part of the pipeline is Phase 17.

## Later changes

Phase 9 added knowledge to three cases, a grader for it, and an evaluation of the search alone
([P9-T09](P9-T09-rag-evaluation.md)).
