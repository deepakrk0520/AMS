# P12-T02 - Input Validation and Sanitization

## Goal

Every text from outside has a limited size and contains nothing invisible.

## Invisible characters

Unicode has characters that nobody sees but that a model reads, for example the "tag" characters. An attacker can write a whole sentence with them. Zero-width characters can also split
a word, so that a filter does not recognise it.

`without_hidden_characters` removes the whole Unicode category C, except line breaks and tabs. Letters of all languages stay.

| Where | What |
|---|---|
| AMS API | All texts of people, alerts and the AI (`ams/text.py`, used in the types `Title` and `Text`) |
| AI backend | Everything that an agent reads, once more |

## Limits

| Input | Limit | What happens |
|---|---|---|
| Texts of people and of the AI | 200 or 5000 characters | 422 |
| Texts of an alert | 1000 characters | **Cut off**, not refused |
| Labels of an alert, alerts in one message | 50, 1000 | 422 |
| Each text for an agent | 3000 characters | Cut off |
| Timeline for an agent | The latest 50 entries | Older ones are left out |
| Search text of a tool | 200 characters | The agent gets an error |

Alerts are cut off because a long text must not prevent an important alert.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_incidents.py
cd ai/ams-agents && uv run pytest tests/test_guardrails.py
```

## Known limits

- Emojis that are joined by zero-width characters fall apart into single ones.
- The size of a whole request is not limited in the API itself. That belongs to a web firewall such as AWS WAF, which is not part of Phase 14.
