# P2-T09 - Backend Integration and API Testing

## Goal

Prove that the modules work together through the real API, including under
simultaneous requests.

## Result

96 tests pass: the 41 from Phase 1 and 55 new ones.

| Test class | Tests | Covers |
|---|---|---|
| `ProductApiTest` | 7 | P2-T01 |
| `CustomerApiTest` | 6 | P2-T02 |
| `InventoryApiTest` | 5 | P2-T03 |
| `CartApiTest` | 6 | P2-T04 |
| `OrderApiTest`, `OrderStatusTest` | 7 | P2-T05 |
| `CheckoutApiTest` | 8 | P2-T06 |
| `PaymentServiceTest` | 4 | P2-T07 |
| `ErrorResponseApiTest` | 7 | P2-T08 |
| `CheckoutConcurrencyTest` | 4 | Overselling, double click, deadlock, double cancel |
| `ShoppingJourneyTest` | 1 | Register, log in, search, buy, ship, deliver |

A run of the packaged application with `curl` confirmed the main flow: create a
product, receive stock, search, add to the cart, a declined payment (402, nothing
changed), then a paid order (201, stock reduced).

## How the API tests work

`support/ApiIntegrationTest` is the base class. It starts the whole application,
sends requests through Spring Security with real tokens, and uses the real
PostgreSQL. It offers short helpers such as `newCustomer()`, `newProduct(...)` and
`checkout(...)`.

- **Separate schema.** The tests use the Compose PostgreSQL but their own
  `api_test` schema, which Flyway creates. Development data is not touched.
- **No cleanup needed.** Every test creates its own customers and products, so
  earlier rows do not matter. To remove them:

  ```bash
  docker exec shopsphere-postgres psql -U shopsphere -d shopsphere -c "DROP SCHEMA api_test CASCADE"
  ```

- **No test transaction.** Requests commit as in production. A surrounding
  rollback would hide exactly what the checkout tests check.
- **Concurrency.** `CheckoutConcurrencyTest` sends requests together on virtual
  threads. With the cart lock and the order version removed, the double-click and
  double-cancel tests fail, so they do test the protection.

The tests use `MockMvcTester`, Spring's AssertJ-based API.

## Verify

```bash
docker compose up -d postgres redis rabbitmq
cd backend/shopsphere-api
set -a; . ../../.env; set +a
./mvnw clean verify
```

The Jenkins pipeline (P1-T10) needs no change: it already starts PostgreSQL and
Redis and runs `mvn test`. The pipeline itself was not run for this ticket.

## API reference

All endpoints are listed in [`docs/api/shopsphere-api.md`](../api/shopsphere-api.md).

## Out of scope

Load tests (P15-T03), browser tests (P3-T09), generated OpenAPI documentation,
and Testcontainers; the project tests against the Compose services (P1-T08).
