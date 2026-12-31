# P13-T06 - Approval-Based Remediation Execution

## Goal

Nothing runs without a person, and exactly what was approved runs.

## From click to action

1. The card shows the sentence that AMS will carry out, and the button says "Approve and run".
2. Approval and order are saved in the same transaction. There is never one without the other.
3. Right before the start, the worker checks everything again.

| Check | At the approval | Before the start |
|---|---|---|
| Role and comment for a high risk ([P12-T07](P12-T07-human-approval.md)) | yes | |
| No other action for this target is running | yes | |
| At most 2 per target and hour | yes | |
| Remediation is switched on | at the proposal | yes |
| The incident is still active | yes | yes |
| The approval is younger than 5 minutes | | yes |

## Why at most 2 per hour

If two attempts did not help, the third will not either. It only hides the problem and annoys users. The approval is then refused with an explanation. This is the **Circuit Breaker** idea for people.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_remediation.py -k "switch or old_approval or one_at_a_time or end_of_the_incident"
```

## Known limits

- There is no mode without approval, on purpose.
- After an approval there are only seconds to change your mind. Stopping the executor is the emergency brake.
