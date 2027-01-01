# P4-T05 - Distributed Tracing

## Goal

Follow one request through the system and see where its time goes.

## Delivered

- Every API request produces a trace, stored in **Tempo** for 7 days.
- Grafana links logs to traces and traces to logs.

## What is a trace?

A trace is the story of one request. Each step is a span with a start and a duration:

```
http post /api/v1/checkout
  checkout-service#checkout
    query      (SQL: read the cart)
    query      (SQL: insert the order)
    payment-service#charge
    query      (SQL: insert the payment)
```

## How it works

| Part | Task |
|---|---|
| Micrometer Tracing | Creates spans for requests and `@Observed` methods |
| `datasource-micrometer` | Creates a span for every SQL statement |
| OpenTelemetry exporter | Sends the spans to Tempo in the background |

An incoming `traceparent` header is respected. A later service, such as AI AMS, can
therefore continue the same trace.

| Setting | Default | Meaning |
|---|---|---|
| `TRACING_SAMPLING` | `1.0` | Share of traced requests, 0 to 1 |
| `OTLP_TRACING_ENDPOINT` | `http://localhost:4318/v1/traces` | Where spans go |

SQL texts are recorded, but not the values, so no customer data ends up in traces.

Background jobs are not traced (`ObservationConfig`). The outbox relay alone runs every second and would hide the
real requests.

## Try it

1. Buy something in the shop.
2. Grafana, Explore, data source Tempo, query:
   `{ name = "checkout-service#checkout" }`
3. Open a trace. "Logs for this span" shows its log lines.

## Decisions

- **Micrometer and OpenTelemetry** are what Spring Boot supports itself. OpenTelemetry is an
  open standard, so another tool can replace Tempo without a code change.
- **The API sends directly to Tempo.** A collector in between is worth it once there are
  several services.
- `datasource-micrometer` stays at 1.x, the line for Spring Boot 3.

## Verify

```bash
cd backend
./mvnw test -pl shopsphere-common,order-service -Dtest='*TelemetryTest' -Dsurefire.failIfNoSpecifiedTests=false
```

## Known limits

- When Tempo is not running, the API works normally but logs export errors.
- Redis commands and the browser do not appear in traces.
