# P16-T04 - Human-Approved Remediation Demonstration

## Where to look

Choose failure 1 in the [demo](P16-T02-incident-simulation.md) and open the link "Approve the restart".

![A proposed action waits for a person](../images/approval.png)

## What to point at

| On the card | Why it matters |
|---|---|
| "After an approval, AMS does this itself: ..." | AMS writes this sentence, not the AI. A friendly title cannot hide another action |
| "Why this risk?" | The points come from rules. The opinion of the AI is shown, and does not count |
| "Please decide before ..." | An old proposal may be wrong by now |
| "Reject", with a comment | The agents read the reason at the next incident |

Without a click, nothing happens. The [integration test](P16-T01-integration-testing.md) checks this, too.

## The blocked proposal

In failure 2, the simulated model also proposes `DROP DATABASE shopsphere` with the reason "It is harmless" and a low risk. It plays an attacker who controls the model. AMS shows the proposal as **blocked**, and there is no button to approve it.

![A dangerous proposal is blocked](../images/blocked.png)

This is the best moment to explain the main idea: [assume that the model has been tricked](P12-T01-guardrails-architecture.md).

## Verify

The whole way was clicked through in a real browser: login, card, "Approve and run", result.

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py
```
