# P20-T01 - Incidents of the New Services

## Goal

Know how good the agents are **before** changing them. The old numbers came from a time when the shop was one application.

## What changed

- The 13 incidents of [P17-T02](P17-T02-golden-dataset.md) now happen in the real services. `frozen-api` became `frozen-service`.
- Five new ones have the topic `service-chain`. The alert comes from one service, and the cause is somewhere else.

| New case | The alert says | The cause |
|---|---|---|
| `checkout-without-payment` | Many errors in order-service | payment-service ran out of memory |
| `slow-checkout` | order-service is slow | A long transaction blocks the stock table of inventory-service |
| `no-tokens` | order-service gets no answers | Keycloak ran out of memory |
| `changed-event` | cart-service cannot read events | A new version of catalog-service renamed a field |
| `innocent-neighbour` | Many errors in catalog-service, and Redis is down | **Not** Redis, but a missing database migration |

The last one is a trap. Even the rules of AMS suspect Redis there.

## Rules

- The new cases were written before the upgrades, and no prompt was changed because of them. Otherwise they would only show that the agents know their exam.
- No case is changed to make a run pass.
- Before and after use the same incidents, the same model, the same examiner and the same computer.

## A mistake in the shop, found by writing the cases

When one service could not reach another, the log said only that *something* did not answer. Neither a person nor an agent could see which one. `GlobalExceptionHandler` in `shopsphere-common` now names the service.

## Verify

```bash
cd ai/ams-agents
uv run python -m evals.cases      # lists the incidents
uv run pytest tests/test_evals.py
```

The numbers: [P20-T06](P20-T06-results.md).

## Known limits

- All incidents are invented, and the same AI assistant wrote the cases and the agents.
- 18 incidents show big differences, not small ones.
