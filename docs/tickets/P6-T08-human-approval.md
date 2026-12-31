# P6-T08 - Human Approval Interface

## Goal

The AI may propose an action, but a person decides.

## What it shows today

**Nothing proposes actions yet, and nothing carries them out.** The AI comes with Phase 7, the rules for
risky actions with Phase 12, and carrying them out with Phase 13. Until then the page is empty, and a
decision is only recorded. The page says so, too.

## Delivered

- Page "Approvals" with the tabs Waiting, Approved and Rejected.
- Tab "Actions" of an incident with its own proposals.
- Each proposal shows what the AI wants to do, why, and the risk. Operators approve or reject it, with
  a comment if they like.

## New in the AMS API

Phase 5 had no place to store proposals, so this ticket adds a table (`0002_proposed_actions.py`) and
three routes in `ams/actions/`:

| Method | Path | Who |
|---|---|---|
| POST | `/ai/incidents/{id}/actions` | AI backend |
| GET | `/actions?status=&incident_id=` | signed in |
| POST | `/actions/{id}/decision` | OPERATOR |

- A decision is final. A second one gets status 409.
- The AI's key cannot approve anything.
- Proposal and decision appear in the incident's timeline and in the audit log.
- Operators get the notification "Approval needed".

## Try it

```bash
curl -X POST http://localhost:8000/api/v1/ai/incidents/<id>/actions \
  -H "X-API-Key: <AMS_AI_API_KEY from .env>" -H "Content-Type: application/json" \
  -d '{"title": "Restart the API", "reason": "It may free the connections", "risk": "HIGH"}'
```

## Decisions

- **The comment is a large text field on purpose.** In a small one, the Enter key would approve the
  action by accident.

## Verify

```bash
cd ai/ams-api && uv run pytest tests/test_actions.py
cd ../../frontend/ams-web && npx vitest run src/test/other.test.jsx
```

## Known limits

- Proposals do not expire, and a proposal can still be decided after its incident has ended. Phase 13
  has to check the current state before it carries anything out.

## Later changes

Since Phase 12, rules decide about the risk and about who may approve, and there are the tabs Expired and Blocked ([P12-T07](P12-T07-human-approval.md)).

Since Phase 13, the card shows what AMS will run after an approval, and its result ([P13-T06](P13-T06-approval-execution.md)).
