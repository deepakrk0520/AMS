# P18-T12 - System, Failure and Load Tests

## Goal

Prove that the services work **together**. All tests of single services were green long before the first of these tests was.

Everything here was measured on 2027-01-01 on a MacBook with 24 GB. Docker may use 10 cores and 8 GB of it.

## The whole system

```bash
node --test tests/infrastructure/infrastructure.test.mjs     # about 16 minutes
```

14 of 14 pass, with 34 containers. New compared to [P16-T01](P16-T01-integration-testing.md): one purchase is followed in the trace through all seven services, and the service that AMS restarts is `catalog-service`.

## Failures during purchases

```bash
node --test tests/resilience/resilience.test.mjs             # about 9 minutes
```

13 of 13 pass.

| Broken | Customers notice | Afterwards |
|---|---|---|
| Redis | Nothing | |
| RabbitMQ | Nothing. Refunds wait | The refund arrives when it is back |
| `order-service`, killed | Errors until it is back | Nothing lost. Interrupted checkouts end after five minutes |
| `payment-service`, killed | No purchases | Nothing lost |
| `inventory-service`, killed | No purchases | Nothing lost |
| `cart-service` stopped | No cart. Products and orders still work | |
| `config-service` and `discovery-service` stopped | Nothing | |
| One of two `catalog-service` stopped | **Nothing. Not one purchase fails** | |
| PostgreSQL | Errors, but quickly | All services recover without a restart |
| Payment provider | 503, the cart stays full | Nobody has paid twice |

**"Nothing lost" is a query over all schemas**, and each number has to be 0: paid orders without a payment, payments without an order, orders and checkouts that hang, events that were not
sent, and wrong stock. No service could run this query. That is the point: only the saga and the events keep the six schemas in agreement.

## Load

```bash
node tests/load/run.mjs 500
```

The same data and the same mix as in [P15-T03](P15-T03-load-testing.md): 10,000 products, 300,000 orders, each service with at most 2 CPUs.

| Requested per second | Errors | Lists, 95 % | Search, 95 % | Checkout, 95 % | Goals |
|---|---|---|---|---|---|
| 500 | 0 of 42,211 | 8 ms | 12 ms | 93 ms | reached. 88 requests were sent too late by the tool while it warmed up |
| 1,000 | 2.9 % of 62,977 | 1.2 s | 1.2 s | 1.5 s | missed |

**What the services cost.** Before the split, one container gave 3 ms for lists and 10 ms for a checkout at 500 requests, and answered 1,000 per second without errors. Now each request passes the gateway, and a checkout calls five
services. On one laptop, all of them share the same processor. What is gained: each service can get more instances, on other computers. This was not measured.

## What these tests found

| Found | Repair |
|---|---|
| **A short rush switched a healthy service off.** The library allowed only 25 requests at once to each service, and the circuit breaker counted "full" as a failure. At 500 requests per second, 10 % failed | 200 at once, and "full" does not count as a failure. `RushTest` proves it |
| The gateway never repeated a request after a broken connection | [P18-T10](P18-T10-gateway.md) |
| `config-service` did not start with the profile of the demo | [P18-T03](P18-T03-discovery-configuration.md) |
| Six services held 60 of 100 database connections, even when nothing happened. Twice as many instances would have been too many | Idle services give connections back |
| Under load, the services used nearly all of their 512 MB | Java gets a smaller share for objects, so more is left for the rest |

And three mistakes of the tests themselves: they asked for a trace before all services had sent their part, they looked for a sentence that had changed, and the customers bought so
fast that the shop was sold out after a minute.

## Known limits

- Only one computer. A slow network between services is not tested.
- The load test does not search for the best number of instances.
