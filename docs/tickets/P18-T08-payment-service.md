# P18-T08 - payment-service

## Goal

Money is never taken twice, and never lost, whatever fails.

## The life of a payment

```
CAPTURED -> REFUND_PENDING -> REFUNDED
CANCEL_PENDING -> CANCELLED
```

- `PUT /internal/payments/{orderId}` charges. A repetition returns the first payment.
- The events `order.cancelled` and `checkout.failed` only **note** that money goes back. `RefundJob` carries it out, and tries again for as long as the provider is away.

## The hard case: nobody knows whether the customer has paid

The provider has taken the money, but the answer got lost. `order-service` gives the checkout up.

1. The event `checkout.failed` arrives. There is no payment here. So the service saves the order as given up, and asks the provider to cancel a possible charge.
2. If the charge comes through later, saving it fails, because the order is already there. The service then returns the money at once.

## Protection against the provider

`PaymentGateway` is an interface with three layers around it ([Decorator](../architecture/design-patterns.md#decorator)): circuit breaker and retry, simulated failures, and the provider itself. The provider knows the id of the
order, so a repeated charge is not a second one.

**No transaction during the call.** A slow provider must not hold connections of the database.

## Known limits

- The provider is simulated. A real one would also send messages of its own (webhooks).
- No partial refunds.
