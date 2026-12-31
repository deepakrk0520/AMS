# P11-T05 - Webhook Integration

## Goal

Let any program react to incidents, for example a workflow in n8n, without AMS knowing it.

## The message

AMS sends every event of an incident to `AMS_WEBHOOK_URL`:

```json
{
  "type": "incident.opened",
  "timestamp": "2026-12-31T10:00:00+00:00",
  "data": {
    "incident": {"id": "...", "title": "Payments fail", "severity": "CRITICAL", "status": "OPEN", "service": "shopsphere-api"},
    "details": {"title": "Payments fail", "severity": "CRITICAL"}
  }
}
```

## Is it really from AMS?

The receiver has a public address, so anybody could send it something. AMS signs each message according to the open standard
[Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks). There are ready-made libraries for checking it.

| Header | Protects against |
|---|---|
| `webhook-signature` | Forged and changed messages (HMAC-SHA256 with a shared secret) |
| `webhook-timestamp` | Old messages that somebody sends again |
| `webhook-id` | Double processing. It is the same for each attempt |

## What the receiver has to do

1. Check the signature, and refuse messages that are older than a few minutes.
2. Remember the ids it has seen: a message can arrive **more than once**.
3. Answer quickly with 2xx, and do the work afterwards.

## Decisions

- **One receiver, in the settings.** Several receivers that users enter themselves would need a check of the addresses, or somebody could let AMS call internal systems (*SSRF*).
- **Redirects are not followed.** They could lead a message to a stranger.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```
