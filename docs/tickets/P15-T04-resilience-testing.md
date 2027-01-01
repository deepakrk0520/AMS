# P15-T04 - Resilience and Failure Testing

> Since the split into services, the test breaks each service on its own. The current results: [P18-T12](P18-T12-system-tests.md).

## Idea

The test breaks one part after the other **while people are shopping**, and then checks two things: what did the customers notice, and is anything lost?

```bash
node --test tests/resilience/resilience.test.mjs     # about 6 minutes, starts its own copy
```

## Results

| Broken | Customers notice | Afterwards |
|---|---|---|
| Redis stopped | Nothing. Every purchase works | |
| RabbitMQ stopped | Nothing. Refunds wait | The refund arrives as soon as RabbitMQ is back |
| API killed during purchases (`SIGKILL`) | Errors until it is back | Nothing lost |
| PostgreSQL stopped | Error 500 | The API recovers without a restart |
| Payment provider fails | 503, the cart stays full | Nobody has paid twice |
| Everything (restore of a backup into a new database) | | The same orders, payments and stock |
| Worker of AMS killed, its Redis restarted | Not the customers' problem | The incident reaches ServiceNow later |

## What "nothing is lost" means

One query counts mistakes. Every number has to be 0:

- paid orders without a payment
- cancelled orders without a refund
- orders that hang in `PENDING`
- events that were not sent
- products whose stock does not match the orders

This is stronger than "the website answers again". The patterns behind it are the [checkout saga](../adr/ADR-005-checkout-saga.md) and the [outbox](../adr/ADR-006-transactional-outbox.md). The test is the proof that they work.

## A bug that the test found

With PostgreSQL away, the API answered **401 instead of 500**. The browser then deleted the session, so an outage of one minute would have logged out every customer.

The reason: since [P15-T01](P15-T01-security-review.md), the API reads the user from the database in each request. That failed, the server went to its page for errors, and this page needed a login as well. Now the error page is public.

It is a good example of why tests of single parts are not enough: the security tests were all green.

## Decisions

- **Stop real containers** and do not simulate an error in the code. That also tests timeouts, connection pools and restarts.
- **No tool for chaos engineering** (Chaos Mesh, Gremlin). `docker compose stop` is enough for one computer.

## Known limits

- A slow network and a lost connection in the middle of an answer are not tested.
- There is only one instance of each program. With several, the crash of one would not be noticed.
