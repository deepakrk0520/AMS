# P2-T03 - Inventory Management

## Goal

Know how much of each product is in stock, and never sell more than that.

## Delivered

- One stock record per product, created automatically with the product.
- Receiving and writing off stock, a reorder level, and a low-stock list.
- Public availability for the shop.
- Migration `V6__create_inventory.sql` (table `inventory`).

## API (under `/api/v1`)

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/products/{productId}/availability` | public | `{productId, quantity, inStock}` |
| GET | `/admin/inventory?lowStock=true` | ADMIN | Stock list, optionally only low stock |
| GET | `/admin/inventory/{productId}` | ADMIN | Stock of one product |
| POST | `/admin/inventory/{productId}/adjustments` | ADMIN | `{"change": 10}` receives, `{"change": -2}` writes off |
| PUT | `/admin/inventory/{productId}/reorder-level` | ADMIN | `{"reorderLevel": 5}` |

## Business rules

- Stock never goes below zero. A larger withdrawal is refused with 409 and, for
  example, `Only 2 of Cable in stock`.
- Stock is low when the quantity is at or below the reorder level.

## How it works

Code: `inventory/`.

Every stock change, from an admin, a checkout or a cancellation, goes through
one method that checks and updates in a single SQL statement:

```sql
update inventory set quantity = quantity + :change
where product_id = :productId and quantity + :change >= 0
```

If no row changed, there was not enough stock. PostgreSQL runs such updates on a
row one after the other, so two buyers cannot both take the last item. A
separate "read, compare, write" would allow exactly that. The table's
`CHECK (quantity >= 0)` states the same rule in the database.

`InventoryService.onProductCreated` listens for `ProductCreated` and runs in the
same transaction, so a product without a stock record cannot exist.

## Decisions

- **Adjust, don't set.** An admin sends a difference. Setting an absolute number
  would overwrite sales made in the meantime.
- **Stock is taken at checkout, not when added to the cart.** Abandoned carts
  therefore never block stock.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest=InventoryApiTest
```

`CheckoutConcurrencyTest` (P2-T09) proves the no-overselling rule with
simultaneous buyers.

## Out of scope

Several warehouses, reservations with a timeout, and a history of stock changes.
Each change is logged (`Stock changed: productId=..., change=...`).
