# P20-T02 - Parallel Specialists and a Lead

## Goal

Logs, metrics and the database are looked at at the same time, by agents that know only their own subject.

## How it works

```mermaid
flowchart LR
  recall --> logs & metrics & database
  logs & metrics & database --> diagnose[diagnose<br/>the lead]
  diagnose -- not sure: only who is asked --> logs & metrics & database
  diagnose --> solutions[recall solutions] --> plan --> report
```

| Agent | Tools | Prompt |
|---|---|---|
| Logs | `list_containers`, `search_logs`, `count_logs` | `collect_logs_v1` |
| Metrics | `system_status`, `find_metrics`, `query_metric` | `collect_metrics_v1` |
| Database | `shop_activity`, `waiting_events`, four `database_...` | `collect_database_v1` |
| Lead | none | `diagnose_incident_v5` |

Each specialist can also search the runbooks. Each has at most 6 tool calls and 7 questions to the model in one round.

The names of this in the books: *orchestrator and workers*, *fan-out and fan-in*, or *map and reduce*.

## Details that matter

**Who writes into the shared state?** Three steps end at the same moment, and all of them add findings. LangGraph needs to know how to combine them: `findings: Annotated[list[Finding], add]`. Without this *reducer*, the last one would win, and LangGraph refuses it with an error. The order is always the same, so finding number 3 is the same one for the lead and for the report.

**One edge each, and not one for all three.** LangGraph can wait for a fixed list of steps before the next one starts. In a second round maybe only one specialist works, and that list would never be complete.

**The lead asks a person, not the crowd.** Before, an open question was a text. Now it is `{specialist, question}`. Only those who are asked work again.

**A crash in the middle.** If the model fails while one specialist still works, the findings of the two others are already saved. After a restart, only the third one is asked again. `test_finished_specialists_are_not_asked_again_after_an_outage` proves it.

**One weak answer is not the end.** With three agents, a useless answer is three times as likely. Before, it ended the investigation. Now the others go on, and the analysis says: "The specialist for logs gave no usable answer."

**Least privilege.** The one who reads logs, where texts of strangers are, has no access to the database any more.

## Files

`ams_ai/workflow.py`, `ams_ai/agents/__init__.py`, `ams_ai/agents/tools.py` (who has which tool), `ams_ai/domain.py` (`Specialist`, `OpenQuestion`), four new prompts.

## Verify

```bash
cd ai/ams-agents && uv run pytest tests/test_workflow.py tests/test_agents.py
```

`test_the_specialists_work_at_the_same_time` lets each one wait for the two others. If they worked one after the other, it would never end.

## Questions in an interview

**When are parallel agents worth it?** When the parts do not need each other's results, and when the model runs somewhere with enough capacity. Our first look into logs, metrics and the database is independent. The diagnosis is not, so it comes afterwards.

**What does it cost?** More tokens, because each agent reads the incident again. And a specialist may miss what would be obvious together with the logs. That is why a second round exists.

**Is it better?** That was measured and not assumed: [P20-T06](P20-T06-results.md).

## Known limits

- An investigation that was interrupted by the update to this version starts from the beginning.
- If one specialist fails because the model is away, the questions of the others at that moment are cut off. Their cost is not in the ledger.
- All three always work in the first round, also if the alert is clearly about one subject.

Decision and alternatives: [ADR-020](../adr/ADR-020-parallel-specialists.md)
