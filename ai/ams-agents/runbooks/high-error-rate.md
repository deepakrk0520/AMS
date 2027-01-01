# HighErrorRate: more than 5 % of all requests fail

## Symptoms

The alert `HighErrorRate` fires for one service. This is a symptom and never the cause itself.

## Checks

1. Which addresses and services fail? `sum by (service, uri, status) (rate(http_server_requests_seconds_count{status=~"5.."}[5m]))`
2. `order-service` with status 503: another service that the checkout needs does not work. Look for `ServiceDown` and PaymentProviderFailing.
   The log line of `order-service` names the other service.
3. All addresses: look at `pg_up` and at `hikaricp_connections_pending`. See DatabaseDown and DatabasePoolExhausted.
4. One address with status 500: search the logs of the service for `ERROR`. The `traceId` in the line leads to the trace in
   Tempo, which shows the way through all services.
5. Did it start with a new version? Compare the time with the last start of the container.

## Solutions

- Solve the cause that the checks have shown. There is no general solution.
- Started with a new version: go back to the version before. Risk: MEDIUM.

A restart without a known cause usually hides the evidence and does not help.
