# ADR-018: A Read Model Only for the Catalogue (CQRS)

## Status

Accepted

## Context

Shoppers want to see the product, its category and whether it is in stock, and they want to filter and sort. Those facts are in two tables and in another service. A call to `inventory-service` for each product list would be slow, and without that service there would be no shop window.

## Decision

`catalog-service` has two models:

- **Commands** of the admins change `products` and `categories`. Data is there once, with all rules.
- **Queries** of the shoppers read `product_views`: one complete row for each product, with indexes for the searches. Changes in the catalogue update it in the same transaction. The stock comes by event from `inventory-service`.

The other services have one model. Their reads and writes look alike, so two models would only be more code.

## Alternatives

- *Joins and a call to the stock for each request*: always up to date, but slow and dependent.
- *A separate search engine such as Elasticsearch*: better search, one more system. The index of PostgreSQL is enough for 10,000 products.
- *Event sourcing*: stores events instead of states. Nobody here asks what the price was at a certain moment, and orders keep their own copy of it.

## Consequences

- Product pages work while `inventory-service` is away.
- "In stock" can be a moment old. Only the reservation in the checkout decides.
- The read model can be built again from the other tables at any time.
