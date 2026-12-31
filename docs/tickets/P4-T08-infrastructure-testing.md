# P4-T08 - Infrastructure Integration Testing

## Goal

Prove with one command that all parts work together.

## Run

```bash
node --test tests/infrastructure/infrastructure.test.mjs
```

Needs Docker and Node.js 20 or newer. A run takes about five minutes. The first run also downloads images.

The test starts its **own copy** of the environment (project `shopsphere-test`, other ports,
own volumes) and deletes it afterwards. Your containers and data are not touched, and `.env`
does not have to be complete. Docker needs enough free memory for both copies.

## What it checks

| Test | Proves |
|---|---|
| Prometheus reaches every target | API, PostgreSQL, Redis and RabbitMQ are measured |
| Web shop shows pages and passes API calls on | nginx and API are connected |
| One purchase can be followed | The order is counted, its log line is in Loki, and the trace id in that line leads to a trace with the SQL statement in Tempo |
| Every dashboard query works | No panel is broken by a renamed metric |
| Failures raise alerts, and the alerts end | A payment outage, slow responses and a stopped Redis are noticed; afterwards the shop sells again |

Result when delivered: all 5 tests pass, and all 105 backend tests.

## How it works

`node:test` is part of Node.js, so nothing has to be installed. The test uses the simulator
from P4-T07 as its client. Telemetry arrives with a delay; `eventually(...)` therefore asks
repeatedly instead of waiting a fixed time.

If a run is interrupted, remove its copy with:

```bash
docker compose -p shopsphere-test --profile app down --volumes
```

## Known limits

- Not part of the Jenkins pipeline. Jenkins runs in a container itself, and the
  configuration files of its workspace cannot be mounted into sibling containers.
- Since Phase 5 the test also covers AMS (see [P5-T10](P5-T10-testing-docs-docker.md)).
- An empty result counts as a working dashboard query.

## Later changes

The test also cancels an order and waits for the refund through RabbitMQ.

Since Phase 8 it also checks that the agents investigate both incidents with real metrics and logs.

Since Phase 15, the helper functions and the simulated services are in `tests/support/`. The load tests
([P15-T03](P15-T03-load-testing.md)) and the resilience tests ([P15-T04](P15-T04-resilience-testing.md)) use them as
well. All three use the same Compose project, so run only one at a time.
