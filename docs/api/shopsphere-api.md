# ShopSphere API

Base path: `/api/v1`. JSON in and out. Details and rules are in the ticket
documents linked below.

## Conventions

- **Sign-in:** `Authorization: Bearer <accessToken>` from `POST /auth/login`.
- **Access:** *public*, *signed in* (any user), or *admin* (role `ADMIN`).
- **Lists** marked "paged" accept `page` (from 0), `size` (default 20, at most 100)
  and `sort` (`name`, or `price,desc`), and return `{ "content": [...], "page": {...} }`.
- **Errors** share one shape: `timestamp`, `status`, `error`, `message`, `path`
  ([P2-T08](../tickets/P2-T08-validation-exceptions.md)).

## Endpoints

### Accounts ([P1-T06](../tickets/P1-T06-security.md), [P2-T02](../tickets/P2-T02-customer-management.md))

| Method | Path | Access |
|---|---|---|
| GET | `/health` | public |
| POST | `/auth/register` | public |
| POST | `/auth/login` | public |
| POST | `/auth/logout` | signed in; ends all sessions of the user |
| GET | `/auth/me` | signed in |
| GET, PUT | `/customers/me` | signed in |
| GET, POST | `/customers/me/addresses` | signed in |
| PUT, DELETE | `/customers/me/addresses/{id}` | signed in |
| GET | `/admin/customers?search=` (paged) | admin |
| GET | `/admin/customers/{id}` | admin |
| PATCH | `/admin/customers/{id}/status` | admin |

### Catalogue ([P2-T01](../tickets/P2-T01-product-category.md))

| Method | Path | Access |
|---|---|---|
| GET | `/products?search=&categoryId=` (paged) | public |
| GET | `/products/{id}` | public |
| GET | `/categories` | public |
| GET | `/admin/products` (paged) | admin |
| POST | `/admin/products` | admin |
| PUT | `/admin/products/{id}` | admin |
| PATCH | `/admin/products/{id}/status` | admin |
| POST | `/admin/categories` | admin |
| PUT, DELETE | `/admin/categories/{id}` | admin |

### Inventory ([P2-T03](../tickets/P2-T03-inventory-management.md))

| Method | Path | Access |
|---|---|---|
| GET | `/products/{productId}/availability` | public |
| GET | `/admin/inventory?lowStock=` (paged) | admin |
| GET | `/admin/inventory/{productId}` | admin |
| POST | `/admin/inventory/{productId}/adjustments` | admin |
| PUT | `/admin/inventory/{productId}/reorder-level` | admin |

### Cart and checkout ([P2-T04](../tickets/P2-T04-shopping-cart.md), [P2-T06](../tickets/P2-T06-checkout-workflow.md))

| Method | Path | Access |
|---|---|---|
| GET, DELETE | `/cart` | signed in |
| POST | `/cart/items` | signed in |
| PUT, DELETE | `/cart/items/{productId}` | signed in |
| POST | `/checkout` (header `Idempotency-Key`) | signed in |

### Orders and payments ([P2-T05](../tickets/P2-T05-order-management.md), [P2-T07](../tickets/P2-T07-payment-simulation.md))

| Method | Path | Access |
|---|---|---|
| GET | `/orders` (paged) | signed in |
| GET | `/orders/{id}` | signed in |
| GET | `/orders/{id}/payment` | signed in |
| POST | `/orders/{id}/cancel` | signed in |
| GET | `/admin/orders?status=` (paged) | admin |
| GET | `/admin/orders/{id}` | admin |
| PATCH | `/admin/orders/{id}/status` | admin |

### Failure simulation ([P4-T07](../tickets/P4-T07-failure-simulation.md))

Only with the Spring profile `fault-simulation`.

| Method | Path | Access |
|---|---|---|
| GET | `/admin/faults` (active failures and their end) | admin |
| PUT | `/admin/faults/{type}?seconds=60` (start, 1 to 3600 seconds) | admin |
| DELETE | `/admin/faults/{type}` (stop) | admin |

## Try it

With the API running and `$ADMIN` holding an admin token (P1-T06 explains how to
make a user an admin):

```bash
B=localhost:8080/api/v1; J='Content-Type: application/json'

curl -X POST $B/admin/categories -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"name":"Audio"}'
curl -X POST $B/admin/products -H "Authorization: Bearer $ADMIN" -H "$J" \
  -d '{"sku":"HP-1","name":"Headphones","price":99.90,"categoryId":"<categoryId>"}'
curl -X POST $B/admin/inventory/<productId>/adjustments -H "Authorization: Bearer $ADMIN" -H "$J" -d '{"change":5}'

# as a customer, with $TOKEN from login
curl "$B/products?search=head"
curl -X POST $B/cart/items -H "Authorization: Bearer $TOKEN" -H "$J" -d '{"productId":"<productId>","quantity":2}'
curl -X POST $B/customers/me/addresses -H "Authorization: Bearer $TOKEN" -H "$J" \
  -d '{"line1":"1 Main Street","city":"Pune","state":"MH","postalCode":"411001","country":"India"}'
curl -X POST $B/checkout -H "Authorization: Bearer $TOKEN" -H "$J" -H "Idempotency-Key: $(uuidgen)" \
  -d '{"addressId":"<addressId>","paymentToken":"tok_visa"}'
```
