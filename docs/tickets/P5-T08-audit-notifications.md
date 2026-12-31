# P5-T08 - Audit Logs and Notification Services

## Goal

Be able to prove who did what, and tell the right people when something happens.

## Audit log

| Method | Path | Who |
|---|---|---|
| GET | `/audit-logs?actor=&entity_id=` | ADMIN |

Each entry has a time, an actor, an action, the id of the object, and details. The actor is an
email address, or `alertmanager`, `ai`, `system` or `command line`.

| Actions | |
|---|---|
| Users | `user.created`, `user.updated` |
| Services | `service.created`, `.updated`, `.deleted`, `.status_changed` |
| Incidents | `incident.opened`, `.updated`, `.status_changed`, `.commented`, `.analysed`, `.reminded` |
| Alerts | `alert.firing`, `alert.resolved` |

- A change and its entry are saved in the same transaction: both or neither.
- **Entries are final.** A trigger in the database refuses to change or delete them, even if the
  code tried to.
- Passwords are never written to it.

## Notifications

| Method | Path | Who |
|---|---|---|
| GET | `/notifications?unread=true` | signed in, only the own |
| POST | `/notifications/read` (mark all as read) | signed in |

| Event | Who is told |
|---|---|
| New incident | all active operators and admins |
| Critical incident still `OPEN` after 15 minutes | the same, once |
| Analysis of the AI is ready | the same |
| Incident assigned | the assigned person |

## How it works

Services report what happened, and do not know who listens (**Observer**, `events.py`):

```python
publish(session, Event(actor, "incident.opened", incident, {"title": incident.title}))
```

- `audit/service.py` records every event.
- `notifications/service.py` decides who is told about which event.

Both run at once and in the same transaction. ServiceNow or chat (Phase 11) can subscribe without changes to
the incident code. See [Design patterns](../architecture/design-patterns.md#observer-domain-events).

## Known limits

- Notifications exist only inside AMS. Email, chat and phone belong to Phase 11.
- Failed logins are not in the audit log.
- A database administrator can still switch the trigger off.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_audit_and_notifications.py
```
