# ADR-011: External Systems through an Outbox and Channels

## Status

Accepted

## Context

AMS has to inform ServiceNow, a chat and other programs. These systems are slow, are sometimes down, and have formats of their own. During an incident, AMS must work
even if all of them fail.

## Decision

- Each message is saved in the same transaction as the change it reports. The worker sends it.
- Each system is a class with the same two methods, and is switched on by its settings.
- Errors are divided into temporary and permanent ones. Temporary ones are repeated with growing pauses.
- AMS is the leading system. From ServiceNow, only the status comes back, and AMS asks for it.

## Reasons

- No message is lost, and none reports something that never happened.
- An outage outside never slows down a user of AMS.
- We already have PostgreSQL and a worker, so no new system is needed.

## Consequences

- Messages arrive a few seconds late, and in rare cases twice.
- The table `deliveries` grows. Delivered messages are deleted after 30 days.
- With many thousands of messages a minute, a message broker would be the better choice.

| Alternative | Why not |
|---|---|
| Celery's own retries | The task lives in Redis, not in our transaction. If the program stops between saving and starting the task, it is lost |
| RabbitMQ, as in the shop | AMS should not depend on a system that it watches |
| An integration platform for everything | One more system, and the rules would be outside of our tests |

More: [Design patterns](../architecture/design-patterns.md), [P11-T07](../tickets/P11-T07-failure-handling.md)
