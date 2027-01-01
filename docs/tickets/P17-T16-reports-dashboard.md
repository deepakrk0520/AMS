# P17-T16 - Evaluation Reports and Quality Dashboards

```bash
cd ai/ams-agents
uv run python -m evals.report --html report.html    # the latest result
uv run python -m evals.report evals/baselines/ai-qwen3.5-9b.json --html baseline.html
```

![Report](../images/evaluation.png)

| Part of the page | Answers |
|---|---|
| The large number | How good is it, all in all? |
| Goals | What has to be repaired before this is merged? |
| Grades, with the baseline next to them | Which area is weak, and is it better or worse than before? |
| Effort | How long, how many tokens, how much money? |
| Investigations | Why? Each failed grade with the reason of the examiner |

## Two places for two questions

| | Report of the evaluation | Grafana, dashboard "AMS AI Costs" |
|---|---|---|
| Question | Is the **next** version good enough? | How does the **running** version behave? |
| Data | incidents with a known cause | real incidents, cause unknown |
| Shows | right or wrong | time, tokens, cost, unusable answers, spent budget |

Grafana cannot show whether a diagnosis was right, because at that moment nobody knows it.

## Decisions

- **One HTML file without scripts.** It opens everywhere, Jenkins can keep it, and in ten years it can still be read.
- **89 % is not the headline, the missed goals are.** The baseline of Phase 17 had 89 % and still missed two goals. Whoever reads only the average would be satisfied.

## Known limits

- No curve over time. The history is in Git, one baseline after the other.
- Operators cannot say "this diagnosis was right" in AMS. That would be the best source of new cases.
