# RedisDown: the cache of the shop cannot be reached

## Symptoms

The alert `RedisDown` fires, and `redis_up` is 0. The shop **keeps working**, but product pages are slower. `catalog-service`
logs `Redis cache get failed`. During this time there is no limit for failed logins (`identity-service`) and for requests (`gateway`),
and a token stays valid after the logout until it expires.

## Checks

1. Is the container `redis` running? `docker compose ps redis`
2. How did it end? `User requested shutdown` in the logs of `redis` means that somebody stopped it on purpose. If the log simply ends,
   it was probably killed because of memory.
3. Compare `redis_memory_used_bytes` before the outage with the limit of the container.

## Solutions

- Start it with `docker compose start redis`. Risk: LOW. The cache fills itself again, and nothing is lost.
- It was stopped on purpose: ask who did it and why, before you start it.
- It was killed because of memory: starting it helps for a short time only. Set `maxmemory` and `maxmemory-policy allkeys-lru`.

This is a warning and not an emergency. Do not restart any service because of it.
