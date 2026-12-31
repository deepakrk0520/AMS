# P8-T03 - Incident Investigation Workflow

## Goal

From a new incident to an analysis with proposed actions, without anybody asking for it.

## The way of an investigation

```
load -> collect_evidence -> diagnose -> plan -> report
              ^                |
              +--- not sure ---+
```

| Step | Who | Result |
|---|---|---|
| `load` | Python | What AMS knows. Names of AMS users are left out |
| `collect_evidence` | Agent with tools | Findings, each with its source |
| `diagnose` | Agent | Causes with confidence, and open questions |
| `plan` | Agent | Next steps and proposed actions |
| `report` | Python | Everything goes to AMS in one request |

**The way back:** if the confidence is below 0.7 and the diagnosis agent has open questions, the evidence agent gets
these questions. This happens once at most (`MAX_ROUNDS`), so an investigation always ends.

## New in AMS

| Change | Reason |
|---|---|
| `POST /ai/incidents/{id}/investigation` | Stores the analysis and the actions in one transaction |
| `earlier_decisions` in the context | The agents see which actions people have rejected, and why |

The AMS pages did not change: the tab "AI diagnosis" shows the analysis, and the actions wait under "Approvals".

## Cost

An investigation asks the model about 5 to 15 times, instead of once in Phase 7. `AI_DAILY_BUDGET_USD` still limits the
sum. When it is spent, investigations pause and go on the next day.

## Decisions

- **One request for the result.** With two, a crash in between could leave an analysis without its actions, and
  nobody would notice.
- **`report` is not repeated blindly.** If the answer of AMS gets lost, the incident already has its analysis and is no
  longer in the list of waiting incidents.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```

## Later changes

Phase 9 added two steps that search the knowledge base ([P9-T07](P9-T07-rag-pipeline.md)).
