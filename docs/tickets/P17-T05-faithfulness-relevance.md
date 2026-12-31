# P17-T05 - RAG Answer Faithfulness and Relevance

| Grade | Question | Who examines |
|---|---|---|
| stays with the facts | Does the evidence support the summary and each step of the causal chain? At least 80 % of them | model |
| invents no numbers | Does every number in the evidence come from the incident or a tool? | code |
| uses the knowledge | Did the answer use the runbook that fits? | code |
| gives relevant steps | Would the next steps end this cause? | model |

For faithfulness, the examiner gets only the evidence and the statements, **not** the real cause. A right guess without evidence is not faithful.

## Who examines the examiner?

`evals/judgements.json` contains 45 answers whose grade is known.

```bash
cd ai/ams-agents
AI_MODEL=ai/qwen3.5:9b uv run python -m evals.judge
```

| Examiner | Same cause? | Supported? | Relevant? | Together |
|---|---|---|---|---|
| `gemma3:4b`, first instructions | 19 of 23 | 9 of 12 | 8 of 10 | 36 of 45 |
| `gemma3:4b`, better instructions | 23 of 23 | 9 of 12 | 7 of 10 | 39 of 45 |
| **`qwen3.5:9b`, better instructions** | 23 of 23 | 12 of 12 | 9 of 10 | **44 of 45** |

What happened: in the first run, the examiner accepted "The database is down" as the cause of a full disk. A person who reads the results sees that this is only the symptom. So two things changed:

- The instructions say it clearly (`judge_cause_v2`): if the real cause says *why* something stopped, an answer that only says *that* it stopped is wrong.
- Seven answers from the first run became new exam questions.

The remaining mistake of `qwen3.5`: it finds "Increase the size of the connection pool" relevant when a lock is the cause. Many people would, too.

## Known limits

- The instructions were improved with the same questions that measure them. For new answers, expect less than 23 of 23.
- Candidate and examiner are the same model, see [ADR-015](../adr/ADR-015-evaluation.md).
