# P12-T07 - Human Approval Workflow

## The way of a proposal

```
AI proposes --> rules --+--> PENDING --+--> APPROVED
                        |              +--> REJECTED
                        |              +--> EXPIRED   after 4 hours, or when the incident is over
                        +--> BLOCKED
```

## Rules

| Rule | Reason |
|---|---|
| Only an admin approves a high risk, and has to write why | Nobody should click it away |
| Every operator may reject, also a high risk | Rejecting is always safe |
| Without a decision, nothing happens | Silence is not an approval |
| Proposals expire | After hours, the situation is a different one. An old approval would be dangerous |
| A decision is final, and a proposal never changes | What was approved is exactly what was read |

## What people see

The risk, each reason with its points, what the AI itself thought, the time that is left, and warnings about the analysis. A person who only sees "Approve?" always clicks yes.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_policy.py tests/test_actions.py
```

## Known limits

- **One person decides.** For the highest risks, many companies want two (*four-eyes principle*). That is a second decision for the same proposal, and an easy extension.

## Later changes

Since Phase 13, an approval can also start the action, if remediation is switched on ([P13-T06](P13-T06-approval-execution.md)).
