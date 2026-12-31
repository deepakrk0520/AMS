# P8-T06 - Resolution Planning Agent

## Goal

Say what to do now, and prepare actions for a person to approve.

## Answer

| Field | Meaning |
|---|---|
| `next_steps` | Checks and steps for the operator |
| `actions` | Up to three changes, each with a reason and a risk |

| Risk | Meaning in the prompt |
|---|---|
| LOW | Users notice nothing, and it can be undone |
| MEDIUM | Something is interrupted for a short time |
| HIGH | Data can be lost, or many users are affected |

## Who decides?

**A person.** An action appears in AMS as `PENDING`, and an operator approves or rejects it
([P6-T08](P6-T08-human-approval.md)). Even an approved action is not carried out automatically; that is Phase 13.

## Learning from decisions

AMS sends earlier decisions of the same service along, with the comments. The prompt says not to repeat an action that was
rejected for the same reason.

## Rules in the prompt

- No action if the diagnosis is unsure or the problem is outside of our systems.
- The smallest change that can be undone. Never delete data.

These are instructions and not a technical barrier. The barrier is the approval.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```

## Later changes

Since Phase 13, AMS can carry out some approved actions, and the agent names their `target` ([P13-T03](P13-T03-recommendations.md)).
