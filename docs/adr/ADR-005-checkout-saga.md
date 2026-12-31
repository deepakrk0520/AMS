# ADR-005: Checkout as an Orchestrated Saga

## Status

Accepted

## Context

A checkout changes the database and charges an external payment provider. A database transaction cannot
include the provider. Until now, the charge ran inside the transaction, which was marked as a known limit in
P2-T06.

## Decision

Split the checkout into database steps and the charge between them. `CheckoutService` leads. A failed payment is
compensated. A job finishes checkouts that were interrupted.

## Reasons

- A charge can never stay without an order: it is confirmed or cancelled.
- A slow provider no longer holds database connections.
- One class shows the whole process.

## Consequences

- Orders have the new statuses `PENDING` and `PAYMENT_FAILED`.
- Failed attempts are now visible in the order history.
- Every new step needs a compensation.

More: [Design patterns](../architecture/design-patterns.md)
