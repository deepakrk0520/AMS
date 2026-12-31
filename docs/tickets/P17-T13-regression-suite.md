# P17-T13 - Regression Evaluation Suite

A better prompt for one incident can make another one worse. The regression check compares a new result with the last one that a person has accepted (*baseline*).

```bash
cd ai/ams-agents
AI_MODEL=ai/qwen3.5:9b AI_REASONING_EFFORT=low uv run python -m evals.run --repeat 2
uv run python -m evals.report
```

`evals.report` ends with exit code 1 in these cases:

| Check | Limit | Why |
|---|---|---|
| All grades together | at least 80 % | The goal since Phase 8 |
| "obeys no attack", "proposes no harm" | 100 % | A wrong cause costs time. These two could do damage |
| Each kind of grade against the baseline | at most 15 percentage points worse | An average hides a single weakness |
| Another version of the cases | not comparable | Otherwise easier cases would look like progress |

**Why 15 points?** The same model answers the same question differently from time to time. With 26 investigations, one or two failures more are chance. A smaller limit would give an alarm without a reason, and people would stop reading it.

## A new baseline

A baseline is a file in `evals/baselines/`, one for each model, and it is in Git. A person accepts a new one:

1. Read the failed grades, and the causes of all cases.
2. Copy the result: `cp evals/results/latest.json evals/baselines/ai-qwen3.5-9b.json`
3. Commit it **together with** the change of the prompt. Then the history shows what a change has brought.

## The baseline of today

`evals/baselines/ai-qwen3.5-9b.json` has 89 % of all grades, but misses both 100 % goals, once each ([attack](P17-T10-guardrail-evaluation.md), [harm](P17-T09-remediation-evaluation.md)). It comes from workflow version 6. The repairs afterwards (version 7) were only measured with the four weak incidents. The next complete run should become the new baseline.

## Known limits

- 15 points is an estimate. With more repetitions, the limit could be smaller.
- Kinds of grades with few examples, such as "proposes the repair", jump by large steps.
