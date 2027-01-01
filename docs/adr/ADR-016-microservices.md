# ADR-016: The Shop Consists of Microservices

## Status

Accepted

## Context

The parts of the shop have different needs. Many people look at products, and few buy. A payment needs the highest care, a product text does not. An error in the cart must not stop the sale of everything else. And each part should have one owner who can change and install it alone.

## Decision

Six business services, cut by business areas and not by technical layers: identity, catalog, inventory, cart, order and payment. In front of them a gateway, beside them a registry and a service for settings. Each business service has its own schema and its own database user.

**How the borders were found.** Three questions: Which data must change in the same moment? It stays together (stock and reservations). Which data has one clear owner? It gets one service (the price belongs to the catalogue, everybody else has copies). What may be away while the rest goes on? It gets separated (the payment).

## Alternatives

- *One application with modules.* Simpler, faster, and right for one small team. But all parts share one fate: one memory leak stops everything, and everything is installed together.
- *More and smaller services*, for example one only for addresses. Each border turns a method call into a network call that can fail. An address is never needed without its customer.
- *A database server for each service.* The strongest separation. Here each service has its own schema and user on one server. The code is ready for the next step: only the address in `DB_HOST` would change.
- *Kubernetes* brings discovery and settings with it. On one computer with Docker Compose, Eureka and Spring Cloud Config do that job.

## Consequences

- One failing service takes away one function, not the shop. Tests stop each service to prove this.
- Each service can have as many instances as it needs.
- **No transaction covers two services.** That is the real price. It is replaced by a saga ([ADR-005](ADR-005-checkout-saga.md)), an outbox ([ADR-006](ADR-006-transactional-outbox.md)) and idempotent receivers.
- Copies of data are a moment old. The checkout therefore asks for the real price and the real stock.
- More memory: about 400 MB for each service, so 3.5 GB in total.
- One database server is still a shared risk: if it stops, all six stop.

More: [Backend architecture](../architecture/backend-architecture.md), [Design patterns](../architecture/design-patterns.md)
