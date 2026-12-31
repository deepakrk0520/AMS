# P9-T08 - Context-Aware Incident Diagnosis

## Goal

A diagnosis that uses the knowledge of the team, and says which.

## What changed for the agents

| Agent | Uses knowledge to | Rule in the prompt |
|---|---|---|
| Evidence | Look at the right metrics and logs | What a runbook says is not a finding. Only what is seen now is one |
| Diagnosis | Compare with known problems | The findings decide, not the knowledge |
| Planning | Follow the tested solution, with its warnings | If a runbook does not fit, ignore it |

The prompts are new versions (`..._v2.md`). The old ones stay, and AMS shows `investigation_v2`.

## "Knowledge used" in AMS

Passages are numbered, like findings. The agents name the numbers they have used, and AMS shows the titles below the analysis, for example
"Runbook: RedisDown: the cache of the shop cannot be reached". The operator can open that runbook and check the advice.

| Part | Change |
|---|---|
| AMS API | Field `sources` in an analysis, migration `0003_analysis_sources.py` |
| AMS pages | List "Knowledge used" in `Analysis.jsx`, only if there is some |

## Decisions

- **Titles and not links.** Runbooks are files in the repository and have no address of their own.
- **A number that does not exist is ignored,** so the agents cannot invent a source.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```

```bash
cd ai/ams-api && uv run pytest tests/test_ai.py
cd frontend/ams-web && npm test
```
