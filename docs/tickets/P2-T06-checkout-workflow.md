# P2-T06 - Checkout Workflow

## Goal

Turn the cart into a paid order, completely or not at all.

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
| 409 | Cart empty, not enough stock, or a product is no longer available |

## Steps

`CheckoutService` runs these steps in one database transaction:

1. If the customer already placed an order with this key, return it.
2. Read and lock the cart items; an empty cart stops here.
3. Copy the shipping address.
4. Save the order with current names and prices.
5. Take the stock of each item.
6. Empty the cart.
7. Charge the payment, last, so nothing is charged when an earlier step fails.

If any step fails, everything rolls back: no order, stock unchanged, cart kept.
The customer can correct the problem and try again with the same key.

## Repeated and simultaneous requests

| Situation | Result |
|---|---|
| The response got lost and the client retries with the same key | The original order is returned; no second charge |
| Double click, or two tabs with different keys | The second request waits for the cart lock, then finds an empty cart (409) |
| Several customers want the last item | One gets it, the others get 409 (P2-T03) |
| Customers buy the same products in a different order | Stock is always taken in product id order, so they cannot deadlock |

The client creates a new key (for example a UUID) per purchase and reuses it only
to retry that purchase. `development-standards.md`, section 5, asks for
idempotency keys on payments. `Idempotency-Key` is also allowed in CORS now, so
the React app can send it.

## Code

`checkout/` contains only the controller, the request and `CheckoutService`. The
service coordinates the other modules through their services and has no tables.

## Known limits

- The customer pays the price at the moment of checkout. If it changed since they
  last loaded the cart, they are not warned.
- The payment runs inside the transaction. That is fine for the simulation. A
  real provider needs a "pending" order that is confirmed after the charge,
  because a database rollback cannot undo an external charge.

## Verify

All tests need the Compose PostgreSQL and Redis:

```bash
docker compose up -d postgres redis
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest='Checkout*Test,ShoppingJourneyTest'
```

## Out of scope

Taxes, shipping costs, discounts, and guest checkout.
