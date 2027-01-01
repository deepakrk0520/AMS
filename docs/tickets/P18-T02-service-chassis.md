# P18-T02 - Shared Library (Service Chassis)

## Goal

Nine services, but errors, security, logs and events are solved only once.

## What is inside `shopsphere-common`

| Package | What a service gets |
|---|---|
| `error` | One form for all errors (`ApiError`), and the exceptions for 404, 409 and 503 |
| `security` | Checks tokens. `/admin` needs the role `ADMIN`, `/internal` the scope `internal` |
| `observability` | Request id, a log line for each request, traces, health, metrics with a password |
| `events` | Outbox, inbox, retry and failed queues |
| `client` | `ServiceClients`: calls to other services with all protections |
| `fault` | Simulated failures, only in the profile `fault-simulation` |

## How it works

Each package has an *auto-configuration*. Spring Boot loads it when the library is there and it fits: `events` only in a service with RabbitMQ, `client` only in a
service that calls others. So a service needs no code for it, as with the starters of Spring itself.

To subscribe to an event, a service needs one bean:

```java
@Bean
EventHandler<OrderPlaced> orderPlaced(CartService carts) {
    return new EventHandler<>("order.placed", OrderPlaced.class, carts::removePurchased);
}
```

## Decisions

- **No business code.** If `Product` were in the library, each change of it would touch every service. So each has its own `Product`, with the fields it needs. That is
  repeated code on purpose.
- **The library also has test helpers**: containers for PostgreSQL, Redis and RabbitMQ, tokens for tests, and `EndpointRules`, which checks each endpoint of a service
  for the right access.

## Known limits

- A bug in the library is a bug in nine services, and its repair needs nine new images.
- Services in another language would need the same again. That is the moment for a service mesh.
