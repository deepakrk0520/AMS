# EventsFailed: an event could not be handled

## Symptoms

The alert `EventsFailed` fires and names a queue `shopsphere.<service>.failed`. The service has tried the event again and again without success
and has put it aside, so that the events behind it are not blocked. The effect depends on the event:

- `shopsphere.payment-service.failed`, `order.cancelled` or `checkout.failed`: a customer does not get the money back.
- `shopsphere.inventory-service.failed`, `order.cancelled` or `checkout.failed`: stock stays reserved for an order that does not exist any more.
- `shopsphere.catalog-service.failed` or `shopsphere.cart-service.failed`: old prices, names or stock are shown.

## Checks

1. Search the logs of the service for `ERROR` and the type of the event. The line contains the id of the event.
2. Was a new version installed shortly before? Then a field of the event may have changed, and the service cannot read it.
3. Look at the message in the management page of RabbitMQ. "Get messages" with "Nack message requeue true" does not remove it.

## Solutions

- Solve the cause first. Otherwise the event comes back to the same queue. If a new version is the reason, go back to the one before. Risk: MEDIUM.
- Then move the messages back with "Move messages" to the queue `shopsphere.<service>`. Risk: LOW. Every service remembers the events
  that it has handled, so none takes effect twice.

Never delete or empty a failed queue. Its events exist nowhere else.
