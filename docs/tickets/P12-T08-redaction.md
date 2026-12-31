# P12-T08 - Sensitive Data Redaction

## Goal

Personal data and secrets do not go to OpenAI. Until now, only email addresses were removed.

## What is removed

| Kind | Example | After it |
|---|---|---|
| Passwords and keys with a name | `DB_PASSWORD=hunter2` | `DB_PASSWORD=[secret]` |
| Tokens, private keys, known API keys | `Bearer 8f14...`, `sk-...` | `[token]`, `[api key]` |
| Passwords in addresses | `postgresql://shop:abc@postgres` | `postgresql://[password]@postgres` |
| Email, phone, IBAN | `ada@example.com` | `[email]` |
| Credit cards | `4111 1111 1111 1111` | `[card number]` |
| Fields with personal data | `lastName=Lovelace` | `lastName=[personal data]` |
| Public IP addresses | `203.0.114.7` | `[ip address]` |

The model still sees *that* there was something. That is often enough for a diagnosis.

## Where?

At the last step before the request leaves (`Redact` in `guardrails/middleware.py`), and in the class for embeddings. So a new tool or a new field cannot be forgotten. `AgentFactory` gives this protection
to every agent.

## Avoiding false alarms

- Card numbers have a check digit (*Luhn*), so most other long numbers stay.
- Private addresses of our containers stay, because the diagnosis needs them.
- Times, order numbers and trace ids stay. There are tests for that.

## Two mistakes that the tests have found

1. **A hole:** in JSON, a line break is written as `\n`. An email address at the start of a line looked like `nada@example.com` with a backslash in front of it, and was not recognised.
2. **An attack:** a long text such as `a.a.a.a...` kept the search for email addresses busy for two minutes (*ReDoS*). One log line could have stopped the service. Now, all repetitions have a limit.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_guardrails.py
```

## Known limits

- **Names and addresses in ordinary sentences are not recognised**, for example "Parcel for Ada Lovelace". That needs a language model that runs on our own machine, for example Microsoft Presidio.
- Phone numbers are recognised only with a country code, for example +91.
- The logs themselves still contain this data. The shop should not write it there in the first place.
