# P4-T02 - Centralized Application Logging

## Goal

Read and search the logs of all containers in one place.

## Delivered

- **Loki** stores the logs for 14 days.
- **Alloy** collects the console output of every container of this Compose project.
- Grafana dashboard "ShopSphere Logs", and a link from each log line to its trace.

## How it works

```
all containers -> console -> Docker -> Alloy -> Loki -> Grafana
```

In Compose the API writes its console output as JSON (`LOGGING_STRUCTURED_FORMAT_CONSOLE`).
A shortened line:

```json
{"@timestamp": "...", "log": {"level": "INFO", "logger": "...CheckoutService"},
 "message": "Order placed: orderId=..., items=1, total=500.00",
 "requestId": "...", "traceId": "...", "spanId": "..."}
```

- `requestId` is also in the `X-Request-Id` response header (P1-T09).
- `traceId` leads to the trace (P4-T05). `RequestLoggingFilter` moved behind the tracing
  filter, so that the access log has it as well.

Alloy adds two labels: `service` (the Compose service) and, for the API, `level`. All other
fields stay in the text. Loki works best with few labels.

## Searching

Grafana, Explore, data source Loki:

| Question | Query |
|---|---|
| All API errors | `{service="api", level="ERROR"}` |
| Everything about one request | `{service="api"} \|= "<request id>"` |
| Slow or failed requests | `{service="api"} \| json \| log_logger="http.access"` |
| Database log | `{service="postgres"}` |

## Decisions

- **Loki** instead of Elasticsearch: much smaller, and it shares Grafana with the metrics.
- **Alloy** instead of Promtail, which its maker has retired.
- **Console output** instead of log files: it works the same for every container.

## Known limits

- An API started outside Docker (`mvnw spring-boot:run`) does not send logs to Loki. It
  still writes `logs/shopsphere-api.log`.
- Alloy needs the Docker socket, which is powerful access. Use this locally only.

## Out of scope

Browser logs from the web shop.
