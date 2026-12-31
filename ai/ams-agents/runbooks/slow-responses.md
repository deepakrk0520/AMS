# SlowResponses: requests take longer than one second

## Symptoms

The alert `SlowResponses` fires: 5 % of all requests take longer than one second. Customers feel that the shop is slow.

## Checks

1. Which addresses are slow? `histogram_quantile(0.95, sum by (le, uri) (rate(http_server_requests_seconds_bucket[5m])))`
2. Is Redis down? Without the cache, each product page asks the database. See RedisDown.
3. Are requests waiting for a connection? `hikaricp_connections_pending` above 0: see DatabasePoolExhausted.
4. Is the processor busy? `process_cpu_usage` near 1.
5. Are there more requests than usual? `sum(rate(http_server_requests_seconds_count[5m]))`
6. Open a slow trace in Tempo. It shows which step takes the time.

## Solutions

- A slow SQL statement: look at it with `EXPLAIN (ANALYZE, BUFFERS)`. An index created with `CREATE INDEX CONCURRENTLY` does not
  block the shop. Risk: LOW.
- Only the checkout is slow: the payment provider may answer slowly. The circuit breaker limits the damage.
- Much more traffic: a second instance of the API helps only if the database has reserves.
