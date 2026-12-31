# P4-T07 - Failure Simulation and Telemetry Generation

## Goal

Create realistic traffic and realistic problems on demand. AI AMS will need both to learn
and to be tested.

## Delivered

- `scripts/simulate.mjs`: simulated shoppers, and a command to switch failures on.
- A protected part of the API that causes the failures.

## Prepare

In `.env`:

```bash
SPRING_PROFILES_ACTIVE=fault-simulation
SIMULATOR_PASSWORD=<a password with at least 8 characters>
```

Then `docker compose --profile app up -d --build`. The script needs Node.js 20 or newer.

## Traffic

```bash
node --env-file=.env scripts/simulate.mjs traffic 10
```

Five shoppers browse, buy and sometimes cancel for ten minutes. One card in ten is
declined. **The script writes to your database:** accounts `sim-...@example.com`, an admin
`sim-admin@example.com`, products `SIM-1` to `SIM-4`, and orders.

## Failures

Run them in a second terminal while there is traffic:

```bash
node --env-file=.env scripts/simulate.mjs fault LATENCY 180
```

| Failure | Effect | Expected alert |
|---|---|---|
| `ERRORS` | Half of all requests fail with 500 | `HighErrorRate` |
| `LATENCY` | Every request waits 2 seconds | `SlowResponses` |
| `SLOW_DATABASE` | Every request runs a 1-second SQL statement | `SlowResponses` |
| `PAYMENT_OUTAGE` | Every checkout fails with 500 | `PaymentProviderFailing`, usually `HighErrorRate` |
| `docker compose stop redis` | Redis is gone | `RedisDown` |
| `docker compose stop rabbitmq` | RabbitMQ is gone | `RabbitMqDown` |
| `docker compose stop postgres` | Everything that needs data fails | `DatabaseDown`, `HighErrorRate` |

The first four end by themselves after the given seconds (at most one hour), or with
`simulate.mjs stop <type>`. Start stopped containers again with `docker compose start`.
Alerts need one to two minutes.

While `ERRORS` is active, a few follow-up errors (400, 409) are normal: a shopper whose
address could not be saved cannot check out.

## How it works

The code is in the package `com.shopsphere.api.fault`:

| Class | Task |
|---|---|
| `FaultController` | `GET`, `PUT /{type}?seconds=`, `DELETE /{type}` under `/api/v1/admin/faults` |
| `FaultSimulator` | Remembers until when each failure is active |
| `FaultInterceptor` | Disturbs requests; login and admin routes keep working |
| `UnreliablePaymentGateway` | Stands in front of the payment provider, inside the circuit breaker |

Start and end by command are logged as `Fault simulation started` and `stopped`. AI AMS
tests can compare a diagnosis with these lines.

## Safety

- Without the profile these classes are not loaded, and the address answers 404.
- Even with it, only admins have access.
- Never set the profile in production.

## Verify

`FaultSimulationTest` and `FaultSimulationOffByDefaultTest`.

## Out of scope

CPU and memory problems, and network faults between containers.

## Later changes

During `PAYMENT_OUTAGE`, a checkout now ends with 503 instead of 500, and the circuit breaker opens. After the
outage it can take about ten seconds until purchases work again.
