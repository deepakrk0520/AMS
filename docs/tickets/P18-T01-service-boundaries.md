# P18-T01 - Service Boundaries

## Goal

Cut the shop into services that can be built, tested, started and repaired alone.

## The result

Six business services: identity (since Phase 19: customer), catalog, inventory, cart, order, payment. Three for technology: gateway, discovery, configuration. The whole picture:
[Backend architecture](../architecture/backend-architecture.md).

## How the borders were found

| Question | Example |
|---|---|
| Which data must change in the same moment? | Stock and its reservations: one service |
| Who decides about a fact? | The catalogue decides about the price. All others have copies |
| What may fail while the rest goes on? | The payment provider: an own service |
| What has a different load? | Many look at products, few buy: catalogue and orders are separate |

## Questions that were difficult

- **Does the stock belong to the product?** No. A text changes once a month, stock with each purchase. And a wrong text is annoying, a wrong stock costs money.
- **Is the payment a part of the order?** No. It has its own rules, its own outages and its own secrets.
- **Is the checkout a service of its own?** No. It would have no data except the orders, and would call `order-service` for everything.

## One repository for all

All services are modules of one Maven project. They share versions and are tested together, and a change that touches two services is one commit.
**The danger:** nothing stops a module from using the classes of another one except discipline. Here no service depends on another: each `pom.xml` names only
`shopsphere-common`.

## Checked

Each service has its own tests, in which the others are simulated. Nothing in the tests of one service starts another one.

## Known limits

- All services use one version number and one repository. With several teams, each would want its own releases.

Decision: [ADR-016](../adr/ADR-016-microservices.md)
