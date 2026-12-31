# P13-T09 - Remediation Audit and Reporting

## Goal

Answer two questions later: "Who allowed this?" and "Is it worth it?"

## Audit

Each change of the state goes through one function (`move`). It writes an event, so no step can be forgotten.

| Event | Meaning |
|---|---|
| `incident.action_decided` | Who approved it, with the comment and the rules at that time |
| `incident.remediation_queued` | What will run |
| `incident.remediation_moved` | Each step |
| `incident.remediation_finished` | The result, with the reason |

They appear in the timeline and in the audit log. The result also goes to the notifications, and to ServiceNow and the chat if they are connected.

## Report

The page "Remediation" shows for the last 30 days how often each action ended in which way and how long it took, the problems that come back, and each single run.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "carried_out"
cd frontend/ams-web && npm test
```

## Known limits

- The report shows whether repairs help. It does not calculate the time saved, because nobody knows how long a person would have needed.
