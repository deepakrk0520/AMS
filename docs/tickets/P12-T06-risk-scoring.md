# P12-T06 - Risk Scoring Engine

## Goal

Decide how dangerous a proposed action is, always in the same way and with reasons that people can check.

## The rules

`ams/actions/policy.py` is a **pure function**: the same proposal always gets the same result, without a database and without a model.

| Reason | Points |
|---|---|
| Kind: scale 20, restart 30, rollback 40, configuration 50, other 50, data 80 | 20 to 80 |
| The cause is uncertain (confidence below 0.5) | +20 |
| People have rejected the same action for this service in the last 30 days | +20 |
| The analysis has warnings | +50 |

| Points | Risk | Who approves |
|---|---|---|
| 0 to 29 | LOW | Operator |
| 30 to 69 | MEDIUM | Operator |
| 70 to 100 | HIGH | Admin, with a reason |

**The AI can raise the risk, but never lower it.** If it says HIGH, the result is at least 70 points. If it says LOW, that changes nothing.

## Forbidden

Some actions are blocked, whatever their points: deleting databases, tables, files or volumes, switching off protection, giving away rights, and running programs from the internet. They are
stored and shown with the status `BLOCKED`, because a person should know that the AI has proposed this.

## Decisions

- **Points instead of a model that judges.** An auditor can follow each point. The numbers are our estimate and not a measurement. Change them when experience shows something else.
- **Title and reason are both checked.** Otherwise the dangerous part could hide in the explanation.
- A harmless proposal that mentions a forbidden command is blocked, too. That is the safer mistake.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_policy.py tests/test_actions.py
```

## Known limits

- The AI says of which kind an action is, and AMS cannot check that. The list of forbidden words helps against lies, but "erase everything" is not on it. In Phase 13, the kind will decide
  what is really carried out, so that a lie has no effect.

## Later changes

Phase 13 added 20 points for an action that did not help the last time ([P13-T03](P13-T03-recommendations.md)).

Phase 17 compared the rules with 36 decided examples and added two rules and more forbidden words ([P17-T11](P17-T11-risk-classification.md)).
