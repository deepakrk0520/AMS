# P5-T04 - Incident Management APIs and Business Logic

## Goal

Record problems, work on them, and see afterwards what happened.

## Life of an incident

```
OPEN -> INVESTIGATING -> RESOLVED -> CLOSED
  |                        ^   |
  +------------------------+   +-> INVESTIGATING (it was not solved after all)
```

Every other change gives status 409. `CLOSED` is final.

## APIs

| Method | Path | Who |
|---|---|---|
| GET | `/incidents?status=&severity=&service_id=&assignee_id=` | signed in |
| GET | `/incidents/{id}`, with alerts and analyses | signed in |
| GET | `/incidents/{id}/timeline` | signed in |
| POST | `/incidents` | OPERATOR |
| PATCH | `/incidents/{id}` (title, description, severity, assignee) | OPERATOR |
| POST | `/incidents/{id}/status` | OPERATOR |
| POST | `/incidents/{id}/comments` | OPERATOR |

Lists take `limit` (at most 100) and `offset`, and return `items` and `total`.

## How it works

- `incidents/models.py` contains the allowed changes as a small table, `ALLOWED_CHANGES`.
- `PATCH` changes only the fields that were sent. `"assignee_id": null` removes the assignee.
- Only active operators and admins can be assigned.
- Every incident belongs to a service.
- **The timeline is not a table of its own.** It is the part of the audit log (P5-T08) that
  belongs to the incident. Comments are entries there, too.

Most incidents are created by alerts (P5-T06). Creating one by hand is for problems that no
alert has noticed.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_incidents.py
```

## Out of scope

Deadlines (SLA), attachments, and links to ticket systems (Phase 11).
