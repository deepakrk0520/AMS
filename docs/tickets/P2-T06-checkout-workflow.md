# P2-T06 - Checkout Workflow

## Goal

Turn the cart into a paid order, or undo everything.

## API

`POST /api/v1/checkout` (signed in), returns 201 and the order.

```http
POST /api/v1/checkout
Authorization: Bearer <token>
Idempotency-Key: 6f1c9a0e-...
Content-Type: application/json

{ "addressId": "<uuid from the address book>", "paymentToken": "tok_visa" }
```

| Status | When |
|---|---|
| 201 | Order placed, or already placed earlier with the same key |
| 400 | Missing `Idempotency-Key`, address or token |
| 402 | Payment declined |
| 404 | The address does not exist or belongs to someone else |
| 503 | The payment provider does not answer; nothing is charged |
| 409 | Cart empty, not enough stock, or a product is no longer available |

## Steps

`CheckoutService` leads through three steps (**Saga**, [ADR-005](../adr/ADR-005-checkout-saga.md)):

1. **Database, one transaction:** lock the customer, so nobody else changes the cart, save the order as `PENDING` with current names and
   prices, take the stock, empty the cart.
2. **Payment provider, no transaction:** charge.
3. **Database, one transaction:** order becomes `PAID`, the payment is stored.

If step 1 fails, it is rolled back. If the payment fails, `CheckoutSteps.undo` replaces step 3: the order
becomes `PAYMENT_FAILED`, stock and cart are restored, and the event `order.payment-failed` cancels the
charge at the provider, in case it did go through. The customer can try again with the same key.

If the API stops between the steps, `CheckoutRecovery` undoes the order after five minutes.

## Repeated and simultaneous requests

| Situation | Result |
|---|---|
| The response got lost and the client retries with the same key | The original order is returned; no second charge |
| Double click, or two tabs with different keys | The second request waits for the lock, then finds an empty cart (409) |
| Several customers want the last item | One gets it, the others get 409 (P2-T03) |
| Customers buy the same products in a different order | Stock is always taken in product id order, so they cannot deadlock |

The client creates a new key (for example a UUID) per purchase and reuses it only
to retry that purchase. `development-standards.md`, section 5, asks for
idempotency keys on payments. `Idempotency-Key` is also allowed in CORS now, so
the React app can send it.

## Code

| Class | Task |
|---|---|
| `CheckoutService` | The process |
| `CheckoutSteps` | The database steps, one transaction each |
| `CheckoutRecovery` | Undoes interrupted checkouts, every minute |

## Known limits

- The customer pays the price at the moment of checkout. If it changed since they
  last loaded the cart, they are not warned.
- While a payment runs, its order is visible as `PENDING`.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest='Checkout*Test,ShoppingJourneyTest'
```

## Out of scope

Taxes, shipping costs, discounts, and guest checkout.
