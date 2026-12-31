# EventsNotDelivered: events wait and do not reach RabbitMQ

## Symptoms

The alert `EventsNotDelivered` fires: `shopsphere_outbox_waiting` has been above 0 for five minutes. Cancelled orders stay in the payment
status `REFUND_PENDING`.

## Checks

1. Is RabbitMQ down? If `RabbitMqDown` fires as well, solve that first.
2. Can the API reach RabbitMQ? Search the logs of `api` for `RabbitMQ is not reachable`.
3. Is it one event or all of them? `SELECT id, type, created_at FROM outbox_messages WHERE published_at IS NULL ORDER BY created_at LIMIT 10;`

## Solutions

- RabbitMQ was down: start it. The events are sent within seconds.
- Wrong user or password after a change: correct `RABBITMQ_*` and restart the API. Risk: MEDIUM.

Refunds that wait in the queue `shopsphere.payments.failed` need a person: they failed for a reason that does not go away by itself. Read the
error, solve it, and move the message back to `shopsphere.payments`.
