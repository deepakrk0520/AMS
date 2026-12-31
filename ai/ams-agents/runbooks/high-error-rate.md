# HighErrorRate: more than 5 % of all requests fail

## Symptoms

The alert `HighErrorRate` fires. This is a symptom and never the cause itself.

## Checks

1. Which addresses fail? `sum by (uri, status) (rate(http_server_requests_seconds_count{status=~"5.."}[5m]))`
2. Only `/api/v1/checkout` with status 503: the payment provider is the problem. See PaymentProviderFailing.
3. All addresses: look at `pg_up` and at `hikaricp_connections_pending`. See DatabaseDown and DatabasePoolExhausted.
4. One address with status 500: search the logs of `api` for `ERROR`. The `traceId` in the line leads to the trace in Tempo.
5. Did it start with a new version? Compare the time with the last start of the container.

## Solutions

- Solve the cause that the checks have shown. There is no general solution.
- Started with a new version: go back to the version before. Risk: MEDIUM.

A restart without a known cause usually hides the evidence and does not help.
