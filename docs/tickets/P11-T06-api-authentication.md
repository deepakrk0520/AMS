# P11-T06 - External API Authentication

## Goal

Each connection uses the safest way that the other side supports.

| Connection | How | Why |
|---|---|---|
| ServiceNow | OAuth 2.0 with client credentials | The secret is sent only to get a token. The token expires by itself |
| Webhook | Signature (HMAC) | The secret is never sent at all |
| Chat | Secret address | Slack offers nothing else for incoming webhooks |
| Monitoring -> AMS | Bearer token | All monitoring systems support it |

## The token of ServiceNow

`ClientCredentials` in `auth.py` fetches a token when it is needed, and uses it until shortly before its end. If ServiceNow refuses it earlier, one new token is fetched. This is built into
the HTTP client, so `servicenow.py` contains nothing about tokens.

## Secrets

- They come from environment variables only and are never saved in the database.
- **A missing secret stops the start.** It should not be noticed first during an incident.
- Errors contain only the type or the HTTP status, never an address or an answer.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```

## Known limits

- In production, the secrets belong in a secret manager. That is part of Phase 14.
