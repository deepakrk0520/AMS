# ADR-006: Transactional Outbox for Events

## Status

Accepted

## Context

ADR-002 decided on RabbitMQ for events. Saving a change and sending a message are two systems: a crash in between
would lose one of them. For refunds, this is not acceptable.

## Decision

Store events in the table `outbox_messages`, in the transaction of the change. A relay sends them to RabbitMQ and
waits for the confirmation. Each service that sends events has its own table.

The receiver stores the id of each event in `processed_messages`, in the transaction of its effect (inbox).

## Reasons

- No event is lost, and none is sent for a change that was rolled back.
- The services work without RabbitMQ; events wait.
- No further system such as Debezium.

## Consequences

- Delivery is at least once. Together with the inbox, each event takes effect exactly once.
- Events can overtake each other, so those about a state carry a version.
- Refunds happen a moment after the cancellation.

More: [Design patterns](../architecture/design-patterns.md)
