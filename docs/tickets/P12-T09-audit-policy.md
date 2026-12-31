# P12-T09 - Audit and Policy Enforcement

## Goal

Later, anybody can find out why an action was allowed, and nobody can go around the rules.

## One way only

Each proposal goes through `actions.service.propose`, and each decision through `decide`. The router, the AI backend and the tests all use these two functions. There is no other way to change a proposal.

## What is written down

| Event | Contains |
|---|---|
| `incident.analysed` | Warnings of the guardrails |
| `incident.action_proposed`, `action_blocked` | Risk, points, all reasons, who may approve, **version of the rules** |
| `incident.action_decided` | Who, with which role, and the comment |
| `incident.action_expired` | That nobody decided |

The version matters: if the rules change in March, a decision of January must still be understandable.

The audit log is saved in the same transaction as the change. A trigger in the database refuses to change or delete its rows ([Phase 5](README.md)).

A refused approval changes nothing, so it is not in the audit log. It appears in the technical log as "Approval refused".

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_policy.py tests/test_actions.py
```

## Known limits

- The owner of the database could remove the trigger. For real proof, the log would have to be copied to a system that AMS cannot change.
