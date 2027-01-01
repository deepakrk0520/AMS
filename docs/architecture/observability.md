# Observability (P1-T09, P4)

Metrics, logs and traces of all services, visible in Grafana.

| Signal | Path | Ticket |
|---|---|---|
| Metrics | each service, PostgreSQL, Redis, RabbitMQ -> Prometheus | [P4-T03](../tickets/P4-T03-prometheus-metrics.md) |
| Alerts | rules in Prometheus | [P4-T06](../tickets/P4-T06-performance-monitoring.md) |
| Logs | all containers -> Alloy -> Loki | [P4-T02](../tickets/P4-T02-centralized-logging.md) |
| Traces | each service -> Tempo | [P4-T05](../tickets/P4-T05-distributed-tracing.md) |
| Dashboards | Grafana | [P4-T04](../tickets/P4-T04-grafana-dashboards.md) |

The dashboard **AMS AI Costs** shows what the language model costs ([P15-T09](../tickets/P15-T09-cost-monitoring.md)). **AMS AI Traces** shows each investigation with its
prompts, tool calls, tokens and costs ([P20-T03](../tickets/P20-T03-ai-tracing.md)). A trace continues through RabbitMQ:
the refund belongs to the same trace as the cancellation.

For programs such as AI AMS:

| What | Request |
|---|---|
| Metrics | `GET http://localhost:9090/api/v1/query?query=...` |
| Alerts | `GET http://localhost:9090/api/v1/alerts` |
| Logs | `GET http://localhost:3100/loki/api/v1/query_range?query=...` |
| Traces | `GET http://localhost:3200/api/search?q=...` and `/api/traces/{id}` |

```
each service ──/actuator/prometheus (Basic auth)──► Prometheus :9090 ──► Grafana :3000
      │ └─ /actuator/health, /info (public inside the network)
      ├─ console (JSON in containers) ──► Alloy ──► Loki ──► Grafana
      └─ traces ──► Tempo ──► Grafana
```

The code for all services is in `backend/shopsphere-common`, package `observability`. Every metric, log line and trace carries the name of its service.

## One request through all services

| What | How |
|---|---|
| Trace | The gateway starts it. Each call passes the header `traceparent` on, and each event stores it in the outbox. So a refund belongs to the trace of the cancellation |
| Request id | `X-Request-Id` is in the answer, in each call between services, and in each log line |

To follow an error: take the request id from the answer, search for it in Loki, and open the `traceId` of the line in Tempo.

## Alerts about causes

One broken part makes others fail. `inhibit_rules` in `infrastructure/alertmanager/alertmanager.yml` hold such consequences back: while `ServiceDown`, `DatabaseDown` or
`PaymentProviderFailing` fires, the error rates of the other services are not reported. So AMS opens an incident for the cause. The price: a second, independent
problem stays hidden until the first one is solved.

## URLs

| What | URL | Notes |
|---|---|---|
| Gateway | http://localhost:8080 | the only service with a port outside of the network |
| Health | http://localhost:8080/actuator/health | public |
| Info | http://localhost:8080/actuator/info | public |
| Metrics | http://localhost:8080/actuator/metrics | Basic auth |
| Prometheus format | http://localhost:8080/actuator/prometheus | Basic auth |
| Prometheus UI | http://localhost:9090 | local only, no auth |
| Grafana | http://localhost:3000 | `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` |

Ports are overridable with `SERVER_PORT`, `PROMETHEUS_PORT`, `GRAFANA_PORT`.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ACTUATOR_PASSWORD` | none | Scrape password for `/actuator/metrics` and `/actuator/prometheus`. Without it they return 401 to everyone. The services and Prometheus need the same value (Compose passes it on). |
| `ACTUATOR_USERNAME` | `prometheus` | Scrape user. `prometheus.yml` assumes the default. |
| `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` | `admin` / `change-me` | Grafana login. Local default only; change for anything shared. |
| `PROMETHEUS_PORT`, `GRAFANA_PORT` | 9090, 3000 | Host ports. |
| `LOG_DIR` | `logs` | Directory of the JSON log files, for services that run directly on your computer. |

## Start and verify

```bash
docker compose --profile app up -d --build     # everything except AMS
docker compose --profile app ps                # all services healthy

curl localhost:8080/actuator/health            # {"status":"UP","components":{...}}
curl -u prometheus:$ACTUATOR_PASSWORD localhost:8080/actuator/prometheus | head
```

Then open http://localhost:9090/targets (all nine targets of the job `shop` should be UP) and
Grafana → Dashboards → ShopSphere → **ShopSphere Overview**. Generate traffic
(e.g. `for i in $(seq 20); do curl -s localhost:8080/api/v1/health; done`) and
the HTTP panels fill within one scrape interval (15s).

`docker compose up -d` without `--profile app` starts only infrastructure,
Prometheus and Grafana. The services of the shop then show DOWN.

## Actuator and security

Exposed endpoints: `health`, `info`, `metrics`, `prometheus` only. `env`,
`beans`, `configprops`, `heapdump`, `loggers` etc. are not exposed.

- `health` and `info` are public. Health lists each component's status
  but never details, hosts or credentials. A business service reports DOWN (503) while
  PostgreSQL is unreachable. Redis and RabbitMQ do not count: without them the services still work.
- `metrics` and `prometheus` require HTTP Basic (`ActuatorSecurityConfig`),
  a separate in-memory user, not an application account. JWTs do not work there.
- `info` shows app name and build version/time only.
- Hardening later: serve actuator on a separate management port not published
  to the host, add TLS, and use secret storage for `ACTUATOR_PASSWORD`.

## Metrics

All built-in (Spring Boot + Micrometer). Prometheus adds the label `service`.
Use it in each query, because one click is counted by the gateway **and** by each service behind it.

| Area | Metrics |
|---|---|
| JVM | `jvm_memory_used_bytes` (heap / non-heap), `jvm_gc_*`, `jvm_threads_*` |
| HTTP | `http_server_requests_seconds_*` (count, duration histogram; tags status, method, uri, outcome) |
| DB pool | `hikaricp_connections_active / idle / pending / max`, `hikaricp_connections_acquire_seconds_*` |
| Redis | `lettuce_command_*` (Redis client command latency and counts); cache `cache_gets_total` (hit/miss), `cache_puts_total`, `cache_evictions_total`; connectivity: `redis_up` of the exporter |
| Calls between services | `resilience4j_circuitbreaker_state`, `resilience4j_bulkhead_*`, `resilience4j_retry_calls_total`, `http_client_requests_seconds_*` |

HTTP latency buckets include 50ms ... 2s so p95/p99 work in Grafana. P4-T03 added
business metrics and leaves actuator requests out of the HTTP numbers.

## Dashboard

`infrastructure/grafana/dashboards/shopsphere-overview.json`, provisioned
automatically with the Prometheus data source (`infrastructure/grafana/provisioning/`).
The list at the top chooses one or more services. Panels: services up, request rate, 5xx error rate, p95
latency, request rate by status, response time p50/p95/p99, 4xx/5xx rate, JVM
heap, heap vs non-heap, threads, DB pool (active/idle/pending/max), DB connection
acquire time. The dashboard is read-only from files; edit the JSON and restart
Grafana (or re-provision) to change it.

## Logging

Spring Boot's Logback defaults, configured for all services in `config-service`
(no custom Logback XML).

- **Console:** text, `LEVEL [requestId] logger : message`. In Docker Compose it is JSON (P4-T02).
- **File:** JSON (ECS format) at `${LOG_DIR:logs}/<service>.log`, rotated at
  10MB, kept 14 days, capped at 200MB for each service. Not in containers. JSON with fields like `@timestamp`,
  `log.level`, `message`, `service.name`, `error.*` and the `requestId` MDC
  entry is easy to search. In Compose, `docker compose logs order-service` shows the console output.
- **Request id:** every request gets `X-Request-Id` (a valid incoming one is
  kept, otherwise a UUID), echoed in the response and added to every log line.
- **Access log** (logger `http.access`): one line per request: method, path,
  status, duration. INFO for 2xx/3xx, WARN for 4xx, ERROR for 5xx; actuator
  scrapes are DEBUG. No query strings, headers, bodies or tokens.
- **Events:** startup/shutdown markers of each service, registration and login success/failure (user id only;
  emails and passwords are never logged), cache failures (WARN), unexpected
  exceptions (ERROR with stack trace, generic message to the client).
- Levels: root INFO, `com.shopsphere` INFO. Change at runtime via env, e.g.
  `LOGGING_LEVEL_COM_SHOPSPHERE=DEBUG`.
