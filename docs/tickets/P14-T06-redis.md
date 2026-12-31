# P14-T06 - Redis Deployment

## Valkey instead of Redis

Valkey is the open continuation of Redis after its change of licence. It speaks the same language, so no program changes, and ElastiCache asks less money for it.

## One cache for two purposes

| Database | Used by | For |
|---|---|---|
| 0 | Shop | Cache of products |
| 1 | AMS | Queue of the worker, failed logins |

They have different needs. A cache may forget; a queue may not. The setting `volatile-lru` solves this: when the memory is full, only entries with an expiry date are removed. Cache entries have one, waiting tasks do not.

## Connection

Encrypted, with a password. The shop needs `SPRING_DATA_REDIS_SSL_ENABLED=true`, AMS an address with `rediss://`.

## Checked

AMS and Celery were tested against a local Valkey 8 with encryption and password.

## Known limits

- By default a single node. If it fails, the shop goes on without a cache, and AMS pauses its background work until a new one is ready. Waiting tasks are lost, but the schedule starts them again.
- `production = true` adds a second node in the other zone.
