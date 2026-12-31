# P2-T07 - Payment Integration and Simulation

## Goal

Charge and refund orders through a replaceable payment provider. For now the
provider is simulated and **no money moves**.

## Delivered

- `PaymentGateway`, the boundary to a provider, and `SimulatedPaymentGateway`.
- Payment records, refunds on cancellation, and
  `GET /api/v1/orders/{id}/payment`.
- Migration `V9__create_payments.sql` (table `payments`, one row per order).

## Test tokens

Checkout sends a `paymentToken`. The token decides the outcome:

| Token | Outcome |
|---|---|
| `tok_declined` | 402 `Payment declined: card was declined` |
| `tok_insufficient_funds` | 402 `Payment declined: insufficient funds` |
| anything else, e.g. `tok_visa` | Approved, with a reference such as `sim_3f0c...` |

Fixed outcomes instead of random ones make every case repeatable in tests and in
later incident simulations.

## How it works

Code: `payment/`.

```java
return switch (gateway.charge(orderId, amount, paymentToken)) {
    case ChargeResult.Approved(String reference) -> reference;
    case ChargeResult.Declined(String reason) -> throw new PaymentDeclinedException(reason);
};
```

`ChargeResult` is a sealed interface with two records. The compiler knows both
outcomes, so neither can be forgotten.

Payment status: `CAPTURED`, then `REFUND_PENDING` when the order is cancelled, then `REFUNDED`.

| Class | Task |
|---|---|
| `ResilientPaymentGateway` | Three tries, and a circuit breaker (**Decorator**) |
| `PaymentGatewayConfig` | Puts the gateway together |
| `PaymentEventListener` | Refunds and cancelled charges, started by events from RabbitMQ |

The charge runs outside of any database transaction. The provider receives the order id, so a repeated
request charges only once. The metric `resilience4j_circuitbreaker_state` shows the breaker.

## Decisions

- **Tokens, never card data.** The API accepts no card number. With a real
  provider, the browser exchanges the card for a token directly.
- **An interface with one implementation** is justified here: architecture rule
  13 asks for adapters around external services.
- **Declined payments leave no payment row,** only an order `PAYMENT_FAILED`. They are
  visible in the log as `PaymentDeclinedException: ...` with the request id.

## Verify

```bash
cd backend/shopsphere-api
./mvnw test -Dtest=PaymentServiceTest     # needs no database
```

`CheckoutApiTest` and `OrderApiTest` cover decline, capture and refund through
the API.

## Out of scope

A real provider and its webhooks, partial refunds, and saved cards. Outages can be
simulated, see [P4-T07](P4-T07-failure-simulation.md).
