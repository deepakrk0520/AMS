# ApiDown: the shop API does not answer

## Symptoms

The alert `ApiDown` fires. Prometheus cannot reach the container `api`: `up{job="shopsphere-api"}` is 0. Customers see
the pages of the shop, but no products, and cannot log in.

## Checks

1. Is the container running? `docker compose ps api`
2. Why did it stop? Search the logs of `api` for `ERROR` and `APPLICATION FAILED TO START`.
3. Is PostgreSQL reachable? `pg_up` must be 1. The API does not start without its database.
4. Did it run out of memory? Look at `jvm_memory_used_bytes` before it stopped, and at `OOMKilled` in `docker inspect`.
5. Was a new version installed shortly before? A failed Flyway migration stops the start.

## Solutions

- The database is down: solve that first (see DatabaseDown). The API starts again by itself.
- The process has crashed or hangs: restart it with `docker compose restart api`. Risk: MEDIUM. Running requests
  fail. An interrupted checkout is undone automatically after five minutes, so nobody pays without an order.
- A new version does not start: go back to the image before it. Risk: MEDIUM. Never delete a migration that has already run.
