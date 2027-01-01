# P18-T05 - catalog-service with a Read Model

## Goal

Product pages are fast and work even if all other services are away.

## Two models (CQRS)

```
admin  -> products, categories  -> product_views  -> shopper
                                       ^
inventory-service -- availability.changed
```

- Admins change `products` and `categories`. All rules are there.
- Shoppers read `product_views`: one row with everything that a page needs.
- Both change in one transaction, so an admin sees the change at once. Only the stock arrives by event.

A single product is also cached in Redis ([Redis](../architecture/redis-caching.md)).

## Two small rules with a big effect

- **The event contains a version.** If "available" and "sold out" arrive in the wrong order, the older one is ignored.
- **`inventory-service` reports only the change between "some" and "none".** Otherwise each purchase would empty the cache.

## Decisions

- **PostgreSQL for the read model**, not Elasticsearch. It has an index for parts of words (`pg_trgm`), and needs no further system.
- **No event sourcing.** The normal tables are the truth, and the read model can always be built from them.

## A bug that a test found

With Redis away, a changed price was saved, but the admin saw an error 500. `WithoutRedisTest` now checks it.

## Known limits

- The page does not show how many are left. The exact number has its own request to `inventory-service`.

Decision: [ADR-018](../adr/ADR-018-read-model.md)
