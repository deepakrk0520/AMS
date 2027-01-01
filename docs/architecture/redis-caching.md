# Redis

Redis holds only data that may get lost. PostgreSQL stays the source of truth.

| Who | What | Key | Lives | Without Redis |
|---|---|---|---|---|
| `catalog-service` | Products that were looked at | `products::<id>` | 10 minutes | Each request goes to the database |
| `identity-service` | Failed logins for each address and account | see `LoginAttempts` | minutes | No limit for wrong passwords here. nginx still has one |
| `identity-service` writes, `gateway` reads | The current session version of a customer | `session-version:<id>` | as long as a token | A new logout is refused with 503. Tokens that were ended before work until they expire |
| `gateway` | Requests in this minute | `requests:<caller>:<minute>` | 1 minute | No rate limit |

Each service uses its own keys. The session version is the one exception: the gateway needs it for each request, and a call to `identity-service` each time
would make every request slower. The key is part of the agreement between these two services.

## The product cache

Pattern: **Cache-aside** ([Design patterns](design-patterns.md#cache-aside)). `ShopProductService.get` asks Redis first, and stores what it had to load from the database.

| Class in `catalog-service/cache` and `view` | Job |
|---|---|
| `CacheConfig` | The cache manager. Values are stored as JSON |
| `CacheNames` | The names of the caches |
| `CacheErrorLogger` | A failing Redis is logged, and the request goes on |
| `ProductCache` | Removes a product **after** its change is saved |

`ProductCache` listens to events that arrive only after the commit. Removing it earlier would be wrong: another request could load the old price from the database and
store it again, just before the new one is saved.

**A bug that a test found.** At first, Spring's own "transaction aware" cache removed the entries. It does so outside of `CacheErrorLogger`. With Redis away, a changed
price was saved, but the admin got an error 500 (`WithoutRedisTest`).

The time limit of ten minutes (`app.cache.ttl`) is the safety net, if removing an entry has failed.

Product lists are not cached. There are too many combinations of search, category, order and page, and the read model answers them fast enough.

## If Redis is away

All services start and work. Connecting and each command give up after two seconds. Redis does not count for the health check, because restarting a service would not
bring Redis back. The alert `RedisDown` reports it.

## Settings

`SPRING_DATA_REDIS_HOST` and `SPRING_DATA_REDIS_PORT`. No password on your own computer, where only Docker and you can reach it. On AWS there is one, and the connection is
encrypted.
