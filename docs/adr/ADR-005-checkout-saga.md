# ADR-005: Checkout as an Orchestrated Saga

## Status

Accepted

## Context

A checkout changes data in five services and charges an external payment provider. Each service has its own schema, so no
database transaction can include all of them, and none could include the provider.

## Decision

`order-service` leads (orchestration). It calls the others one after the other and saves its own state after each important
step. If a step fails, the event `checkout.failed` makes the others undo their part. `CheckoutRecovery` ends checkouts that were
interrupted: forward if the customer has paid, otherwise back.

The payment is the **point of no return** (pivot). Everything before it can be undone, everything after it is repeated until it works.

## Reasons

- A charge can never stay without an order: it is confirmed or returned.
- A slow provider does not hold database connections.
- One class shows the whole process.
- The steps forward are calls, because the customer waits. The steps back are events, because they must happen even if the other
  service is away at that moment.

## Alternatives

- *Choreography*: each service reacts to events of the others. Less coupling, but nobody can read the process in one place, and the
  customer would have to wait for the result in some other way.
- *Two-phase commit*: locks data in all services until the slowest has answered. Payment providers do not offer it.
- *A workflow engine such as Temporal or Camunda*: worth it for many or long processes. For one with five steps, a table is enough.

## Consequences

- Orders have the statuses `PENDING` and `PAYMENT_FAILED`.
- The steps are not isolated: for a moment, stock is reserved for an order that may still fail.
- Every step must be safe to repeat. So each call carries the id of the order.
- `order-service` knows five others. That is the price for the clear process, and the reason why no other service calls anybody.

More: [Design patterns](../architecture/design-patterns.md#saga)
