# ServiceDown: a service of the shop does not answer

## Symptoms

The alert `ServiceDown` fires: `up` is 0 for the service in the alert. What customers notice depends on the service:

- `gateway`: the pages of the shop open, but show no data at all.
- `keycloak`: nobody can log in or sign up. Who is signed in can go on for up to five minutes, until the token has to be renewed.
- `customer-service`: no profile, no addresses and no checkout. Products and orders can still be seen.
- `catalog-service`: no products and no checkout.
- `inventory-service`, `cart-service`, `order-service`, `payment-service`: no checkout. Products can still be seen.
- `config-service`, `discovery-service`: nothing at first. But no service can start, and no new address is found.

## Checks

1. Is the container running? `docker compose ps <service>`
2. Why did it stop? Search the logs of the service for `ERROR` and `APPLICATION FAILED TO START`.
3. Is PostgreSQL reachable? `pg_up` must be 1. The business services do not start without their database.
4. Is `config-service` up? No service starts without its settings.
5. Did it run out of memory? Look at `jvm_memory_used_bytes` before it stopped, and at `OOMKilled` in `docker inspect`.
6. Was a new version installed shortly before? A failed Flyway migration stops the start.

## Solutions

- The database is down: solve that first (see DatabaseDown). The service starts again by itself.
- The process has crashed or hangs: restart it with `docker compose restart <service>`. Risk: MEDIUM. Running requests
  fail. An interrupted checkout is finished or undone automatically after five minutes, so nobody pays without an order.
- A new version does not start: go back to the image before it. Risk: MEDIUM. Never delete a migration that has already run.

Restart only the service with the problem. The others protect themselves with circuit breakers and recover by themselves.
