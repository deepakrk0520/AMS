# P4-T06 - Application Performance Monitoring

## Goal

Notice when the shop gets slow or fails, and find the reason quickly.

## Delivered

- Dashboard "ShopSphere Performance".
- Eight alert rules in Prometheus.

## The dashboard

| Panel | Use |
|---|---|
| Apdex | One number for user satisfaction, 1 is best. Under 250 ms counts fully, under 1 s half |
| Endpoints | Traffic, speed and errors of each API route, slowest first |
| Where checkout spends its time | Whole checkout compared with the payment |
| Slow requests, slow SQL statements | Links to the traces |
| CPU, garbage collection | Is the process itself the problem? |

## The alerts

| Alert | Fires when (for one minute) | Severity |
|---|---|---|
| `ApiDown` | the API does not answer | critical |
| `DatabaseDown` | PostgreSQL is unreachable | critical |
| `HighErrorRate` | more than 5% of requests fail with 5xx | critical |
| `PaymentProviderFailing` | payments fail for technical reasons | critical |
| `SlowResponses` | 5% of requests take over 1 s | warning |
| `DatabasePoolExhausted` | requests wait for a connection | warning |
| `RedisDown`, `RabbitMqDown` | the service is unreachable | warning |

Declined cards do not raise an alert. They are normal business.

The rules are in `infrastructure/prometheus/alerts.yml`. Their state is on
http://localhost:9090/alerts, on the dashboards, and at `/api/v1/alerts` for programs.

## Finding a cause: an example

1. `SlowResponses` fires.
2. "Endpoints" shows that all routes are slow, not one.
3. "Slow requests": a trace shows one SQL statement that takes a second.
4. "Logs for this span" shows what the API was doing.

`simulate.mjs fault SLOW_DATABASE` (P4-T07) produces exactly this case.

## Known limits

- Nobody is notified yet: no email, no chat. AI AMS is meant to read the alerts later.
- The limits (5%, one second) are starting values. Adjust them to real traffic.
- With very little traffic a single error can exceed 5%.
