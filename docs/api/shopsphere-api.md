# ShopSphere API

Base path: `/api/v1`. JSON in and out. Every request goes to the gateway, and the headings name the service
that answers. Details and rules are in the ticket documents linked below.

## Conventions

- **Sign-in:** `Authorization: Bearer <access token>`. The token comes from Keycloak, with OpenID Connect ([P19-T03](../tickets/P19-T03-web-login.md)). The addresses for it
  are in `<shop>/realms/shopsphere/.well-known/openid-configuration`.
- **Access:** *public*, *signed in* (any user), or *admin* (role `ADMIN`).
- **Lists** marked "paged" accept `page` (from 0), `size` (default 20, at most 100)
  and `sort` (`name`, or `price,desc`), and return `{ "content": [...], "page": {...} }`.
- **Errors** share one shape: `timestamp`, `status`, `error`, `message`, `path`
  ([P2-T08](../tickets/P2-T08-validation-exceptions.md)).
- **Too many requests:** above 600 per minute, the gateway answers 429 with the header `Retry-After`.
- **A service is away:** the gateway answers 503. The other services go on working.

## Endpoints

### Customers: customer-service ([P19-T02](../tickets/P19-T02-customer-service.md), [P2-T02](../tickets/P2-T02-customer-management.md))

| Method | Path | Access |
|---|---|---|
| GET, PUT | `/customers/me` | signed in |
| GET, POST | `/customers/me/addresses` | signed in |
| PUT, DELETE | `/customers/me/addresses/{id}` | signed in |
| GET | `/admin/customers?search=` (paged) | admin |
| GET | `/admin/customers/{id}` | admin |
| PATCH | `/admin/customers/{id}/status` | admin |

### Catalogue: catalog-service ([P2-T01](../tickets/P2-T01-product-category.md))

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

### Inventory: inventory-service ([P2-T03](../tickets/P2-T03-inventory-management.md))

| Method | Path | Access |
|---|---|---|
| GET | `/products/{productId}/availability` | public |
| GET | `/admin/inventory?lowStock=` (paged) | admin |
| GET | `/admin/inventory/{productId}` | admin |
| POST | `/admin/inventory/{productId}/adjustments` | admin |
| PUT | `/admin/inventory/{productId}/reorder-level` | admin |

### Cart: cart-service, and checkout: order-service ([P2-T04](../tickets/P2-T04-shopping-cart.md), [P2-T06](../tickets/P2-T06-checkout-workflow.md))

| Method | Path | Access |
|---|---|---|
| GET, DELETE | `/cart` | signed in |
| POST | `/cart/items` | signed in |
| PUT, DELETE | `/cart/items/{productId}` | signed in |
| POST | `/checkout` (header `Idempotency-Key`) | signed in |

### Orders: order-service, and payments: payment-service ([P2-T05](../tickets/P2-T05-order-management.md), [P2-T07](../tickets/P2-T07-payment-simulation.md))

| Method | Path | Access |
|---|---|---|
| GET | `/orders` (paged) | signed in |
| GET | `/orders/{id}` | signed in |
| GET | `/orders/{id}/payment` | signed in |
| GET | `/orders/{id}/details` (the gateway puts order and payment together) | signed in |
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

Through the gateway, the path also names the service: `/admin/faults/payment-service/PAYMENT_OUTAGE`.

### Gateway

| Method | Path | Access |
|---|---|---|
| GET | `/health` | public |

### Between the services ([ADR-017](../adr/ADR-017-tokens-between-services.md))

These paths have no `/api/v1`, and the gateway has no route to them. They need the token of a service, with the scope `internal`.

| Method | Path | Service | For |
|---|---|---|---|
| GET | `/internal/carts/{customerId}` | cart | what the customer wants to buy |
| PUT | `/internal/carts/{customerId}/purchases/{orderId}` | cart | remove what was bought, once for each order |
| GET | `/internal/products?ids=` | catalog | current names and prices |
| GET | `/internal/customers/{customerId}/addresses/{addressId}` | customer | the delivery address |
| PUT | `/internal/reservations/{orderId}` | inventory | take the stock, once for each order |
| PUT | `/internal/payments/{orderId}` | payment | charge, once for each order |
| GET | `/internal/payments/{orderId}` | payment | was the order paid? |

## Try it

With the shop running and `$ADMIN` holding an admin token (P1-T06 explains how to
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
