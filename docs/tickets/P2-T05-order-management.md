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
PENDING ----> PAID ----> SHIPPED ----> DELIVERED
   |            |
   v            v
PAYMENT_     CANCELLED
FAILED
```

`OrderStatus.canBecome` holds these rules in one `switch`. Any other change is a
409, for example `Order is SHIPPED and cannot become CANCELLED`.

`PENDING`, `PAID` and `PAYMENT_FAILED` are set only by the checkout
([P2-T06](P2-T06-checkout-workflow.md)). An admin who tries gets a 409.

## Business rules

- Cancelling puts the items back in stock at once. The refund follows a moment later
  through RabbitMQ ([ADR-006](../adr/ADR-006-transactional-outbox.md)). It works the same for customers and admins.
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
  rolled back. Stock is returned once and the refund is requested once.
- `hibernate.default_batch_fetch_size=50` loads the items of a whole page in one
  query instead of one query per order.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest='OrderApiTest,OrderStatusTest'
```

## Out of scope

Partial cancellation, returns after delivery, tracking numbers, and
notifications. The events `order.placed`, `order.cancelled` and `order.payment-failed` are
published to RabbitMQ; AI AMS does not listen to them yet.
