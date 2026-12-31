# P11-T08 - Integration Testing

## Goal

Test the connections without sending anything to real systems.

| Level | What is simulated | File |
|---|---|---|
| AMS tests | The network. Database, OAuth and signatures are real | `ai/ams-api/tests/test_integrations.py` |
| Full-system test | ServiceNow, chat and webhook, as one small container | `tests/infrastructure/fake-integrations.mjs` |

## What the full-system test does

1. A foreign monitoring system reports "Disk full".
2. A ticket appears in ServiceNow, a message in the chat, and a signed message at the webhook. The test checks the signature.
3. Somebody resolves the ticket in ServiceNow.
4. The incident in AMS is resolved.

## Worth a look

- `test_a_lost_answer_does_not_create_a_second_ticket`: the most difficult error, because it looks like a failure but was a success.
- `test_our_unsent_change_wins`: both sides change something at the same time.
- `test_a_comment_does_not_undo_a_change_in_servicenow`: found by reading the code again. The first version had this mistake, and all other tests passed.
- `test_the_signature_equals_the_example_of_the_standard`: our signature is checked against an example from outside, not only against our own code.

## Verify

```bash
cd ai/ams-api && uv run pytest
cd frontend/ams-web && npm test
node --test tests/infrastructure/infrastructure.test.mjs   # from the root, about 8 minutes
```

## Known limits

- The simulated ServiceNow behaves as we have understood the real one. Only a test with a real instance can show whether that is right.
