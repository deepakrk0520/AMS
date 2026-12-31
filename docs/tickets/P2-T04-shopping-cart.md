# P2-T04 - Shopping Cart

## Goal

A signed-in customer collects products and sees the current total.

## Delivered

- Add, change, remove and clear, always for the caller's own cart.
- Migration `V7__create_cart_items.sql` (table `cart_items`).

## API (under `/api/v1`, signed in)

| Method | Path | Purpose |
|---|---|---|
| GET | `/cart` | Items and total |
| POST | `/cart/items` | `{"productId": "...", "quantity": 2}`; adds to what is already there |
| PUT | `/cart/items/{productId}` | `{"quantity": 3}`; replaces the quantity |
| DELETE | `/cart/items/{productId}` | Remove one product |
| DELETE | `/cart` | Empty the cart (204) |

Every call except the last returns the updated cart, so the frontend needs no
second request:

```json
{
  "items": [ { "productId": "...", "sku": "HP-1", "name": "Headphones", "unitPrice": 99.90,
               "quantity": 2, "lineTotal": 199.80, "available": true } ],
  "total": 199.80
}
```

## Business rules

- A request may carry a quantity from 1 to 99.
- A product appears once per cart; adding it again increases the quantity.
- Only active products can be added. If one is deactivated later it stays in the
  cart with `"available": false`, and checkout refuses it.
- Prices are always the current product prices. They are fixed when the order is
  placed.

## How it works

Code: `cart/`. There is no `Cart` entity: a cart is the set of `cart_items` rows
of one customer, so an empty cart needs no row and no creation step.
`CartResponse` calculates the totals.

Every change locks the customer first, so all changes of one cart happen one after
another ([P15-T03](P15-T03-load-testing.md)). `lockItems` is only for checkout and is
explained in [P2-T06](P2-T06-checkout-workflow.md).

## Decisions

- **PostgreSQL, not Redis.** The project uses Redis only as a cache that may be
  lost at any time (P1-T08). A cart must survive that, and checkout needs it in
  the same transaction as the order.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest=CartApiTest
```

`CartApiTest` covers totals, repeated adds, replacing, removing, clearing,
separate carts, inactive products and 401.

## Out of scope

Guest carts, coupons, taxes, shipping costs, and stock checks while adding.
