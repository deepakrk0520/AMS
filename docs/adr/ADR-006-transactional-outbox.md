# ADR-006: Transactional Outbox for Events

## Status

Accepted

## Context

ADR-002 decided on RabbitMQ for events. Saving a change and sending a message are two systems: a crash in between
would lose one of them. For refunds, this is not acceptable.

## Decision

Store events in the table `outbox_messages`, in the transaction of the change. A relay sends them to RabbitMQ and
waits for the confirmation. Refunds and cancelled charges are the first consumers.

## Reasons

- No event is lost, and none is sent for a change that was rolled back.
- The shop works without RabbitMQ; events wait.
- No further system such as Debezium.

## Consequences

- Delivery is at least once: consumers must tolerate repetition.
- Refunds happen a moment after the cancellation (`REFUND_PENDING`).
- The backend tests need RabbitMQ.

More: [Design patterns](../architecture/design-patterns.md)
