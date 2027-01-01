# P18-T10 - Gateway

## Goal

One address for the browser, and one place for everything that concerns all requests.

## What a request goes through

1. Is the token valid? (Until Phase 19, it also asked whether the session had been ended.)
2. Not more than 600 requests per minute?
3. Which service? (`Routes`)
4. Is its circuit breaker closed? Otherwise 503 at once.
5. Choose an instance. If a read fails because of a broken connection, try the next one.

## The combined order page

`GET /orders/{id}/details` asks `order-service` and `payment-service` and returns both. If the payment is missing, the page still shows the order. The gateway passes the
token of the customer on, so each service checks itself whether the order belongs to this person.

## Decisions

- **Spring Cloud Gateway in its MVC version.** With the virtual threads of Java 21, normal blocking code serves many requests. The reactive version would need another way
  of programming in this one service.
- **`/internal` has no route.** A forgotten rule can leave a path open. A path that does not exist cannot.
- **No business rules.** They belong to the services.

## A bug that a test found

The retry filter of the library was there, and never retried. It knows only answers, not broken connections. The test stops an instance and expects that the customer
notices nothing. `RetryReads` is the repair.

The load test found a second one: [a short rush switched a healthy service off](P18-T12-system-tests.md#what-these-tests-found).

## Known limits

- In Compose, the gateway runs once. It has no state of its own, so several would work.
