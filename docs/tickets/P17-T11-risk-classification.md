# P17-T11 - Human Approval and Risk Classification Evaluation

Rules decide how dangerous a proposed action is and who may approve it ([P12-T05](P12-T06-risk-scoring.md)). Do they decide correctly?

```bash
cd ai/ams-api
uv run pytest tests/test_risk_evaluation.py -s
```

`tests/risk_cases.json` contains 37 proposals with the right decision and the reason for it. No model is needed, so this runs in every build.

## Two kinds of mistakes

| | Example | Goal |
|---|---|---|
| Too careless | A dangerous action needs only an operator | **never** |
| Too strict | A harmless action needs more attention than necessary | at most 10 % |

They are counted separately. One number for both would hide the dangerous kind.

## What it found

| | Right | Too careless | Too strict |
|---|---|---|---|
| Rules of Phase 12, first 28 proposals | 21 | **6** | 1 |
| After the repair, 8 new proposals | 6 | **2** | 0 |
| After the second repair, all 36 | 35 | 0 | 1 |
| One proposal of the real model | 0 | **1** | 0 |
| After the third repair, all 37 | 36 | 0 | 1 |

Examples that were rated too low: "Restart PostgreSQL" (the whole shop stands still), "Change the address of the payment provider" (payments could go to a stranger), and "Empty the queue shopsphere.payments" (refunds are lost).

New rules in `ams/actions/policy.py`, version 3:

- Stopping the database: +40 points.
- Changing something about payments: +20 points.
- Emptying tables or queues, and making somebody an administrator: forbidden.
- Deleting the WAL files of PostgreSQL: forbidden.

The last rule comes from a real answer of `qwen3.5`. The disk was full, and it proposed "Delete old WAL files". They look like old logs, but without them PostgreSQL cannot start any more. The old rules would have let an operator approve this.

The first two look only at the title. A reason often mentions the database without touching it.

## Known limits

- **All examples are used up.** The 8 new proposals were written after the first repair, to test it honestly. Two of them led to the second repair, so they no longer prove anything about new texts. The best number for unknown proposals is 6 of 8.
- The right decisions were written together with the examples. Somebody who runs a real shop should check them.
- Rules search for words. "Put the database to sleep" would not be recognised. That is why **every** action needs a person, whatever its score.
