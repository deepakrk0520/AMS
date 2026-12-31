# P2-T01 - Product and Category Management

## Goal

Give the shop a catalogue: anyone can browse it, admins maintain it.

## Delivered

- Categories: list, create, update, delete.
- Products: search, details, create, update, activate/deactivate.
- Migration `V4__create_catalog.sql` (tables `categories`, `products`).
- Pagination for list endpoints: 20 per page by default, at most 100
  (`spring.data.web.pageable.max-page-size`).

## API (under `/api/v1`)

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/products?search=&categoryId=&page=&size=&sort=` | public | Active products; `search` matches name or SKU, ignoring case |
| GET | `/products/{id}` | public | One active product |
| GET | `/categories` | public | All categories by name |
| GET | `/admin/products` | ADMIN | All products, including inactive ones |
| POST | `/admin/products` | ADMIN | Create (201) |
| PUT | `/admin/products/{id}` | ADMIN | Replace the details |
| PATCH | `/admin/products/{id}/status` | ADMIN | `{"active": false}` hides, `true` shows again |
| POST / PUT / DELETE | `/admin/categories`, `/admin/categories/{id}` | ADMIN | Manage categories |

Example product request:

```json
{ "sku": "HP-1", "name": "Headphones", "description": "Over-ear", "price": 99.90, "categoryId": "<uuid>" }
```

A page looks like this:

```json
{ "content": [ ... ], "page": { "size": 20, "number": 0, "totalElements": 1, "totalPages": 1 } }
```

## Business rules

- A SKU and a category name are unique (409 otherwise).
- The price is at least 0.01 and has at most two decimals.
- A category that still has products cannot be deleted (409).
- Products are never deleted, only deactivated, because past orders refer to
  them. An inactive product is a 404 in the public API.

## How it works

Code: `product/`. `ProductController` and `CategoryController` only map HTTP to
`ProductService` and `CategoryService`.

- `ProductRepository.searchActive` is one JPQL query with an optional category
  filter. `@EntityGraph` loads the category in the same query.
- Creating a product publishes `ProductCreated` inside the same transaction.
  Inventory listens to it (P2-T03), so the catalogue does not know about stock.
- `SecurityConfig` opens `GET /products/**` and `GET /categories`. Admin routes
  are covered by the existing `/api/v1/admin/**` rule from P1-T06.

## Decisions

- **Public browsing.** Shoppers expect to see products before signing in.
- **Prices use `BigDecimal` / `NUMERIC(12,2)`.** Floating point cannot hold money
  exactly. There is one currency; none is stored.
- **`PagedModel`** gives the page JSON a stable shape, which Spring does not
  promise for a raw `Page`.

## Verify

All tests need the Compose PostgreSQL, Redis and RabbitMQ:

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw test -Dtest=ProductApiTest
```

`ProductApiTest` covers public search, the category filter, deactivation and
reactivation, update, duplicate SKU, deleting a used category, and 401/403.

## Out of scope

Images, product variants, currencies, full-text search, and caching the
catalogue in Redis.
