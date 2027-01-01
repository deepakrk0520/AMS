# RabbitMqDown: RabbitMQ does not answer

## Symptoms

The alert `RabbitMqDown` fires. Customers can still buy and cancel. Everything that services tell each other is **delayed**:
refunds, released stock and new prices. The events wait in the table `outbox_messages` of each service. `EventsNotDelivered` follows after about five minutes.

## Checks

1. Is the container `rabbitmq` running? `docker compose ps rabbitmq`
2. Search the logs of `rabbitmq` for `alarm`. With too little memory or disk space, RabbitMQ accepts no more messages.
3. How many events are waiting? `shopsphere_outbox_waiting`

## Solutions

- Start it with `docker compose start rabbitmq`. Risk: LOW. The services send the waiting events by themselves, and no refund is lost.
- Memory or disk alarm: make space. RabbitMQ then continues by itself.

Never empty a table `outbox_messages`, and never delete a queue `shopsphere.*`. They contain refunds that customers are waiting for.
