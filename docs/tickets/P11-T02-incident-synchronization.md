# P11-T02 - Incident Synchronization

## Goal

An incident in AMS and its ticket in ServiceNow always say the same, no matter where somebody changes something.

## AMS -> ServiceNow

| AMS | ServiceNow |
|---|---|
| Title, description | Short description, description |
| Severity `CRITICAL`, `WARNING`, `INFO` | Impact and urgency 1, 2, 3 |
| Status `OPEN`, `INVESTIGATING`, `RESOLVED`, `CLOSED` | State 1, 2, 6, 7 |
| Comments, analyses, decisions | Work notes |

Only `servicenow.py` knows these numbers (**Anti-Corruption Layer**). The rest of AMS keeps its own words.

## ServiceNow -> AMS

The worker asks every 30 seconds for the state of the tickets. If a person has resolved a ticket there, AMS resolves the incident with the same note.

| Alternative | Why not |
|---|---|
| ServiceNow calls AMS | Faster, but AMS would have to be reachable from the internet, and ServiceNow would need rules of its own |

## Three difficult cases

**No duplicate tickets.** If the answer gets lost, AMS does not know whether the ticket exists. So it first searches for the id of the incident, which every ticket carries in
`correlation_id`. Creating a ticket is therefore *idempotent*.

**No echo.** A change that comes from ServiceNow is not sent back.

**Both sides change something at the same time.** The table `tickets` remembers the last state on which both sides agreed. So AMS can tell who has changed something. If AMS has
unsent changes, those win.

Only a change of the status sends the state. If every message sent it, a comment written in AMS would undo what a person has just done in ServiceNow.

## State instead of steps

A message contains only the note. All other fields are read when it is sent. So a message that arrives hours late still brings the ticket up to date, and never to an old state.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```

## Known limits

- Only the status comes back, no comments and no severity.
- Only the newest 100 tickets that are not closed are read.
- If an answer gets lost, a work note can appear twice.
- The names of AMS users do not go to ServiceNow, but comments do, with everything written in them.
