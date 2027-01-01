# Backend Architecture of the Shop

Nine programs in Java 21 with Spring Boot 3.5 and Spring Cloud 2025.0. Each one has one job and runs in its own container. Why it was cut this way: [ADR-016](../adr/ADR-016-microservices.md).

## The services

```mermaid
flowchart TB
  web[web shop] --> gw[gateway]
  web -- "login" --> kc[Keycloak]
  gw --> customer & catalog & inventory & cart & order & payment
  subgraph Services
    customer[customer-service]
    catalog[catalog-service]
    inventory[inventory-service]
    cart[cart-service]
    order[order-service]
    payment[payment-service]
  end
  order -- "1 cart, 5 empty it" --> cart
  order -- "2 address" --> customer
  order -- "2 prices" --> catalog
  order -- "3 reserve stock" --> inventory
  order -- "4 charge" --> payment
  catalog & inventory & cart & order & payment <-- events --> mq[[RabbitMQ]]
  customer -- "block an account" --> kc
  config[config-service] -. settings .-> Services
  discovery[discovery-service] -. addresses .-> gw & Services
```

| Service | Job | Schema and database user | Works without |
|---|---|---|---|
| `gateway` | The only way in. Routes, rate limit, combined order page | none | any single service |
| `customer-service` | Customers and addresses | `customer` | everything else. To block an account it needs Keycloak |
| `catalog-service` | Products and categories. A read model for shoppers | `catalog` | RabbitMQ, Redis, all other services |
| `inventory-service` | Stock, and reservations for orders | `inventory` | RabbitMQ |
| `cart-service` | One cart for each customer, with a copy of the product data | `cart` | all other services |
| `order-service` | Orders. Leads the checkout | `orders` | RabbitMQ. For a checkout it needs the other five |
| `payment-service` | Payments and refunds | `payment` | RabbitMQ |
| `config-service` | The settings of all services, as files with a history in Git | none | |
| `discovery-service` | Knows the address of each running instance (Eureka) | none | |

**Keycloak** is not one of our programs. It does the login and signs all tokens, for people and for services ([ADR-019](../adr/ADR-019-keycloak.md)). Without it nobody can sign in,
but whoever is signed in can go on for a few minutes.

`shopsphere-common` is a library, not a service: errors, security, events, calls between services, logs. It contains **no business code**, because shared business code would tie the services together again.

## Three rules

1. **Only the owner touches a schema.** Each service has its own PostgreSQL user, and that user cannot even see the tables of the others. Whoever needs foreign data asks the service or keeps a copy.
2. **A service calls another one only if it needs the answer now.** Only `order-service` does that, during a checkout. Everything else is an event.
3. **Each service can be built, started, tested, changed and scaled alone.** Its tests simulate its neighbours.

## Calls and events

Calls between services go to paths under `/internal`. The gateway has no route to them, and the token must have the scope `internal`.

| Event | From | Who listens, and what it does |
|---|---|---|
| `product.changed` | catalog | inventory and cart renew their copies of name, price and status |
| `availability.changed` | inventory | catalog shows "Out of stock" |
| `order.placed` | order | cart removes the items, if the direct call has failed |
| `order.cancelled` | order | inventory returns the stock, payment returns the money |
| `checkout.failed` | order | the same two: they undo what they have done |

An event carries a version. An old event that arrives late cannot overwrite newer data.

## The way of a checkout

```mermaid
sequenceDiagram
  participant O as order-service
  participant C as cart
  participant X as customer, catalog
  participant I as inventory
  participant P as payment
  O->>O: note that a checkout is running
  O->>C: items
  O->>X: address, prices
  O->>I: reserve stock
  O->>O: save the order as PENDING
  O->>P: charge
  alt everything worked
    O->>C: remove the items
    O->>O: order PAID, event order.placed
  else something failed
    O->>O: order PAYMENT_FAILED, event checkout.failed
    O-->>I: give the stock back
    O-->>P: give the money back
  end
```

If `order-service` stops in the middle, `CheckoutRecovery` ends the checkout after five minutes. If the customer has paid, it completes the order, otherwise it undoes everything.

## Inside a service

```
backend/
  pom.xml               versions and settings for all modules
  Dockerfile            one file for all services: --build-arg SERVICE=cart-service
  shopsphere-common/    the library
  order-service/
    src/main/java/com/shopsphere/order/
      checkout/         the saga
      order/            the order itself
      client/           calls to other services
    src/main/resources/db/migration/   its tables (Flyway)
  ...
```

Packages follow the business, not the technology: a feature has its controller, service, entities and records together. Most classes are not `public`, so Java itself keeps the borders.

- Controllers check the input and pass it on.
- API answers are records, never entities. So a changed table does not change the API.
- All errors have one shape (`ApiError`), in every service.
- No interface for a class that has only one version. `PaymentGateway` has several, so it is one.

## Settings

`backend/config-service/src/main/resources/service-config` has one file for all services and one for each. Values that differ between environments, and all secrets, come from environment variables: `${DB_PASSWORD}`. The service itself replaces them, so **config-service never sees a secret**.

A service does not start without its settings. Once it runs, it does not need `config-service` any more.

## Tests

| Kind | What | Where |
|---|---|---|
| One service | Its real API, with a real PostgreSQL, Redis and RabbitMQ from Testcontainers. Its neighbours are simulated | `src/test` of each module |
| Rules of the endpoints | Each endpoint is locked as it should be, and is in the [API document](../api/shopsphere-api.md) | `EndpointRulesTest` |
| All together | [System, failures, load](../tickets/P18-T12-system-tests.md) | `tests/` |

```bash
cd backend && ./mvnw -T3 verify
```

More: [Design patterns](design-patterns.md), [all endpoints](../api/shopsphere-api.md), [tickets of phase 18](../tickets/README.md)
