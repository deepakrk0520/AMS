# P11-T01 - ServiceNow Integration Foundation

## Goal

Connect AMS with ServiceNow, the system in which many companies manage their tickets, without letting it shape or slow down AMS.

## How it works

```
change of an incident --+--> table incidents
   (one transaction)    +--> table deliveries --> worker, every 5 seconds --> ServiceNow, chat, webhook
```

AMS does not call ServiceNow while a user waits. It saves a message **in the same transaction** as the change, and the worker sends it. This is the
**Transactional Outbox**, as in the shop ([ADR-006](../adr/ADR-006-transactional-outbox.md)).

| Without it | What happens |
|---|---|
| Call ServiceNow first, then save | If saving fails, there is a ticket for an incident that does not exist |
| Save first, then call | If the program stops in between, the ticket is never created, and nobody notices |

## Parts in `ams/integrations/`

| File | Task |
|---|---|
| `delivery.py` | Stores messages, sends them, repeats them |
| `servicenow.py`, `chat.py`, `webhook.py` | One class for each system (**Strategy**) |
| `http.py` | What does an error mean? |
| `auth.py` | OAuth and signatures |
| `router.py` | For admins: what has not arrived? |

To add another system, for example email or Jira, write one class with `message()` and `send()`, and add it to `create_channels`.

## To connect a real ServiceNow

You need an instance. ServiceNow offers free ones for developers.

1. Create an OAuth application for the *client credentials* grant, and give its user the right to read and write incidents.
2. Put the address, the id and the secret into `.env` (`AMS_SERVICENOW_...`, see `.env.example`).
3. Set `AMS_SERVICENOW_CLOSE_CODE` to a resolution code of your instance. The names differ from company to company, and ServiceNow normally refuses to
   resolve a ticket without one.
4. Start AMS again.

**This has been tested only with a simulated ServiceNow.** Expect small corrections with a real one, because every company configures its own.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```
