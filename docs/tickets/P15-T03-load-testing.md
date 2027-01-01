# P15-T03 - Load and Performance Testing

> The numbers on this page are from before the split into services. The current ones: [P18-T12](P18-T12-system-tests.md).

```bash
node tests/load/run.mjs 500      # requests per second. Takes about 2 minutes
```

The script starts its own copy of the shop, fills it, sends the load with [k6](https://k6.io), shows the slowest SQL statements and removes everything.

## The setup

| | |
|---|---|
| Data | 10,000 products, 20,000 customers, 300,000 orders |
| API | One container with 2 CPUs |
| Load | 20 seconds rising, then 60 seconds steady |
| Mix | Lists 35 %, searches 25 %, product pages 35 %, own orders 5 %. In addition, one purchase per ten requests |

**The number of requests is fixed, not the number of users** (*open model*). With a fixed number of users, a slow shop gets fewer requests, and the result looks better than it is.

**Goals:** below 1 % errors, and 95 % of the answers within 300 ms (product page 200 ms, checkout 800 ms).

## Results

After the changes of [P15-T05](P15-T05-database-performance.md):

| Requested per second | Errors | Lists, 95 % | Search, 95 % | Checkout, 95 % | Goals |
|---|---|---|---|---|---|
| 500 | 0 of 42,300 | 3 ms | 6 ms | 10 ms | reached |
| 1,000 | 0 of 81,444 | 386 ms | 368 ms | 683 ms | missed, but no errors |

So this one container serves about 500 requests per second with a large reserve. Close to 1,000, requests start to wait. The next step would be a second container, and not more tuning.

## A bug that the load test found

One checkout in thousands ended with an error 500: `deadlock detected`. It needed two checkouts of the same customer at the same moment, for example in two tabs.

```
Request A: holds item 1, waits for item 2
Request B: holds item 2, waits for item 1     -> PostgreSQL stops one of them
```

The checkout locked each item of the cart. The rows were sorted, but deleting them later needs a stronger lock, and new items came in between.

**Solution:** each change of a cart first locks *one* row, the customer. Then there is nothing to wait for in a circle. `CheckoutConcurrencyTest` now sends 100 simultaneous requests of one customer. It failed before the change and passes after it.

## Decisions

- **k6** and not JMeter or Gatling: the test is a small JavaScript file, and it needs only one container.
- **Not in Jenkins.** The result depends on what else the computer is doing. A test that fails by chance is soon ignored.

## Known limits

- Load, API and database run on the same laptop and compete for it. On AWS, the numbers will be different. Compare only results from the same computer.
- Browsing goes directly to the API, without nginx.
- 80 seconds do not find a slow memory leak. That needs a test of several hours.
