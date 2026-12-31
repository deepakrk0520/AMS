# P2-T05 - Order Management

## Goal

Customers follow and cancel their orders; admins move them along to delivery.

## Delivered

- Order history, details, cancellation and the status lifecycle.
- Migration `V8__create_orders.sql` (tables `orders`, `order_items`).

Orders are created by checkout ([P2-T06](P2-T06-checkout-workflow.md)).

## API (under `/api/v1`)

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/orders` | signed in | Own orders, newest first |
| GET | `/orders/{id}` | signed in | One own order |
| GET | `/orders/{id}/payment` | signed in | Its payment |
| POST | `/orders/{id}/cancel` | signed in | Cancel before it ships |
| GET | `/admin/orders?status=PAID` | ADMIN | All orders, optionally by status |
| GET | `/admin/orders/{id}` | ADMIN | Any order |
| PATCH | `/admin/orders/{id}/status` | ADMIN | `{"status": "SHIPPED"}` |

## Status lifecycle

```
PAID ----> SHIPPED ----> DELIVERED
  |
  +------> CANCELLED
```

`OrderStatus.canBecome` holds these rules in one `switch`. Any other change is a
409, for example `Order is SHIPPED and cannot become CANCELLED`.

There is no "pending" status: an order exists only once its payment succeeded.

## Business rules

- Cancelling puts the items back in stock and refunds the payment, in one
  transaction. It works the same for customers and admins.
- Another customer's order is a 404.

## How it works

Code: `order/`.

- **Orders are snapshots.** `OrderItem` copies the SKU, name and price, and the
  order copies the address. Later changes to a product or address never alter a
  past order.
- `OrderItem` is an `@Embeddable` record in an `@ElementCollection`: items belong
  to their order and never change, so they need no identity of their own.
- **`@Version` handles simultaneous changes.** If two requests cancel the same
  order, or one ships it while another cancels, the slower one gets a 409 and is
  rolled back. Stock is returned once and the refund happens once.
- `hibernate.default_batch_fetch_size=50` loads the items of a whole page in one
  query instead of one query per order.

## Verify

All tests need the Compose PostgreSQL and Redis:

```bash
docker compose up -d postgres redis
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest='OrderApiTest,OrderStatusTest'
```

## Out of scope

Partial cancellation, returns after delivery, tracking numbers, and
notifications. RabbitMQ order events for AI AMS (ADR-002) are not published yet.
