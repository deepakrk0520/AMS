# EventsNotDelivered: events wait and do not reach RabbitMQ

## Symptoms

The alert `EventsNotDelivered` fires: `shopsphere_outbox_waiting` has been above 0 for five minutes. The services
no longer hear from each other: refunds of cancelled orders are late, stock is not given back, and new prices do not reach the cart.

## Checks

1. Is RabbitMQ down? If `RabbitMqDown` fires as well, solve that first.
2. Can the service reach RabbitMQ? Search the logs of the service in the alert for `RabbitMQ is not reachable`.
3. Is it one event or all of them? `SELECT id, type, created_at FROM <schema>.outbox_messages WHERE published_at IS NULL ORDER BY created_at LIMIT 10;`

## Solutions

- RabbitMQ was down: start it. The events are sent within seconds.
- `ACCESS_REFUSED` in the logs: each service has its own login, and its password or its rights are wrong. Run `docker compose up broker-setup`,
  which creates all logins again, and restart the service. Risk: MEDIUM.

`EventsFailed` is a different alert: an event has arrived but could not be handled, and waits in the queue `shopsphere.<service>.failed`. That
needs a person, because the reason does not go away by itself. Read the error in the logs of the service, solve it, and move the message back
to `shopsphere.<service>`.
