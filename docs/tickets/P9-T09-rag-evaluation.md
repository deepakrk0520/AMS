# P9-T09 - RAG Evaluation

## Goal

Know whether bad answers come from a bad search or from bad thinking.

## Two levels

| Level | Question | How |
|---|---|---|
| Search | Is the right document found? | `python -m evals.retrieval` |
| Whole investigation | Is it used, and is the diagnosis right? | `python -m evals.run` ([P8-T09](P8-T09-agent-evaluation.md)) |

## Evaluation of the search

`evals/questions.json` has 18 questions and the document that should be found: the nine alerts, and nine descriptions in other words, such as "Pages load
like treacle since this morning".

```bash
cd ai/ams-agents
uv run python -m evals.retrieval --only-words              # free, needs no key
uv run --env-file ../../.env python -m evals.retrieval     # less than one cent
```

| Number | Meaning |
|---|---|
| first place | How often the right document is the first hit |
| among 5 | How often it is among the five passages that the agents get. The most important one |
| MRR | Average of 1/place. 1.0 is perfect |

It compares the search by words, by meaning, and both together. So a change, for example another limit or model, can be judged by numbers.

### Result on 2026-12-31

| Search | First place | Among 5 | MRR |
|---|---|---|---|
| Words | 67 % | 100 % | 0.81 |
| Meaning | not measured yet | | |
| Both | not measured yet | | |

The last two need a real key. **Until then it is not proven that the search by meaning improves the result.**

## Evaluation of the whole investigation

Three cases now contain knowledge. The new grader "uses the knowledge" checks whether the fitting runbook is named as a source. In
`misleading-history`, an earlier incident points to the wrong cause, and the agents should not follow it.

## Known limits

- Nine runbooks are a small collection, so finding the right one is easy. Add questions as it grows.
- Questions and runbooks have the same author. Questions from real operators would be a harder test.
