# P11-T04 - Notification Integration

## Goal

Tell people where they already are, in the chat, and not only inside AMS.

## When does AMS write?

| Event | Message |
|---|---|
| New incident | "CRITICAL: new incident" |
| Analysis ready | "The AI has finished its analysis" |
| Action proposed | "Approval needed: ..." |
| 15 minutes without anybody working on it | "Nobody is working on this" |
| Resolved | "Resolved" |

Each message has a link to the incident. Incidents with the severity `INFO`, comments and small changes are left out. A channel that writes too much is soon muted.

## To connect Slack

Create an app with an *incoming webhook* in Slack, and put its address into `.env` as `AMS_CHAT_WEBHOOK_URL`. Whoever knows this address can write to the channel, so AMS treats it
as a secret: it never appears in a log or an error.

## Safety

The three characters `&`, `<` and `>` are replaced. Otherwise, the title of an alert could contain `<!channel>` and wake up everybody.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```

## Known limits

- One channel for everything. Different channels for different services would need rules for who gets what.
- No email. It would be one more class like `Chat`, and needs a mail server.
- No buttons in the chat. Approving there would need a check of who has clicked.
