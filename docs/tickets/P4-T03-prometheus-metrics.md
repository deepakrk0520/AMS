# P4-T03 - Prometheus Metrics Integration

## Goal

Measure the whole system, including the business and not only the API process.

## Delivered

| Source | Prometheus job | Examples |
|---|---|---|
| Each service of the shop | `shop` | requests, JVM, SQL, business numbers |
| PostgreSQL | `postgres` | connections, transactions, size |
| Redis | `redis` | memory, commands |
| RabbitMQ | `rabbitmq` | queues, memory |

New metrics in the API:

| Metric | Meaning |
|---|---|
| `shopsphere_order_value_count`, `_sum` | Orders placed and their total value |
| `shopsphere_orders_cancelled_total` | Cancelled orders |
| `shopsphere_checkout_seconds_*` | Number, duration and errors of checkouts |
| `shopsphere_payment_charge_seconds_*` | The same for payments |
| `jdbc_query_seconds_*` | SQL statements |

## How it works

**Business numbers.** `CheckoutSteps` and `OrderService` publish the events `OrderPlaced`
and `OrderCancelled`. `BusinessMetrics` listens and counts:

```java
@TransactionalEventListener
void on(OrderPlaced event) {
    orderValue.record(event.total().doubleValue());
}
```

The listener runs only after the database has committed. A checkout that fails and rolls
back is never counted.

**Durations.** `@Observed` on a method measures it, and also adds it to the trace:

```java
@Observed(name = "shopsphere.payment.charge")
public void charge(...)
```

The label `error` holds the exception name, or `none`. A declined card is
`PaymentDeclinedException`; any other name means a technical problem.

## Changes to existing behaviour

Health checks and Prometheus scrapes no longer count as HTTP requests. They would have
made up most of the traffic.

## Verify

```bash
docker compose --profile app up -d --build
open http://localhost:9090/targets
```

All targets should be UP. `TelemetryTest` checks the business numbers.

## Known limits

- Counters start at zero when the API restarts. Prometheus functions such as `increase`
  handle that; the database remains the source for exact figures.
- The exporter uses the application's database user. A shared environment should have a
  user with fewer rights.
