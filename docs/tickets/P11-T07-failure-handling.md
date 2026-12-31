# P11-T07 - Integration Failure Handling and Retries

## Goal

Other systems fail. No message may get lost, and AMS must keep working.

## The most important question

*Can the same message succeed later?*

| Answer of the other side | Meaning | What AMS does |
|---|---|---|
| No connection, timeout, 5xx, 408, 429 | Temporary problem | Tries again |
| 401, 403 | Our access is wrong, the message is fine | Tries again, until somebody has corrected it |
| Other 4xx, 3xx | The message or the address is wrong | Gives up at once |
| A bug in our code | | Gives up, so the other messages can continue |

## Pauses

10 seconds, 20, 40 and so on, up to 3 hours, 13 attempts in all. Together that is at most about 9 hours. The pauses

- **double**, so that a system that is starting again is not flooded,
- have a **random part**, so that not all messages come back in the same second,
- respect the header `Retry-After`, with which the other side says how long to wait.

## Order

A message waits until all earlier ones about the same incident have arrived. "Resolved" never overtakes "opened". Other incidents are not affected.

When a system has a problem, the worker stops with it until the next run. The other systems continue: their messages are separate (**Bulkhead**).

## When AMS gives up

- The operators get a notification, and the timeline of the incident shows it.
- Admins see all messages on the page **Integrations**, with a button "Try again".

## At least once

If an answer gets lost, AMS sends again although the message has arrived. "Exactly once" is not possible between two systems. So each receiver must be able to notice repetitions: ServiceNow by the `correlation_id`,
the webhook by the `webhook-id`. In the chat, a message may appear twice.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```

## Known limits

- While a message is being sent, its row stays locked and one database connection is in use, for at most a few timeouts of 10 seconds. That is fine for a handful of messages. For
  thousands, the worker should first mark the rows and then send without an open transaction.
