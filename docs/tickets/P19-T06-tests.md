# P19-T06 - Tests and Their Results

Measured on 2027-01-01 on the same MacBook as [P18-T12](P18-T12-system-tests.md).

| Test | Result | Duration |
|---|---|---|
| Services, each alone | 246 of 246 | 1 minute |
| Pages of the shop | 29 of 29 | 2 seconds |
| AMS and agents | 403 of 403 | 1 minute |
| Plan for AWS | 7 of 7, without an account | |
| The whole system | 17 of 17 | 15 minutes |
| Failures during purchases | 14 of 14 | 5 minutes |
| Demo, both failures | both found and resolved | 12 minutes |

The login was also clicked through in a real browser: sign-up, return to the wanted page, renewal of an old token, logout.

## New tests of the whole system

- The addresses that Keycloak gives to the browser are those of the shop, and its administration cannot be reached there.
- A blocked customer cannot sign in any more.
- Each service uses its own login at RabbitMQ, and nobody the admin.
- **Without Keycloak**, people who are signed in go on shopping.

## Load

| Requested per second | Errors | Lists, 95 % | Search, 95 % | Checkout, 95 % |
|---|---|---|---|---|
| 500, Phase 18 | 0 of 42,211 | 8 ms | 12 ms | 93 ms |
| 500, now | 0 of 42,006 | 7 ms | 11 ms | 55 ms |

One goal was missed, as before: the load tool sent 24 requests too late while it warmed up, and only 10 are allowed.

The gateway no longer asks Redis about ended sessions. Whether that explains the faster checkout was not examined: each number comes from a single run. Logins are **not** part of this test, because 90 shoppers sign in
before it starts. Keycloak makes each password check slow on purpose.

## What these tests found

| Found | Repair |
|---|---|
| **After a restart of PostgreSQL, the first sign-ups failed.** Keycloak used old connections that were already dead | It checks each connection before use. 8 of 8 sign-ups work after a restart, before it was 6 of 8 |
| The login did not work in a real browser, although all tests were green | [P19-T03](P19-T03-web-login.md) |

And three mistakes of the tests themselves:

- The simulator cancelled one order in ten by itself. Now and then, a test then cancelled the same order again and waited for a refund that had already happened. This was older than Phase 19.
- The test for password guessing still used the old address of the login.
- The load test did not wait until the gateway had found the catalogue. Before, the slower login had hidden that.

## Verify

```bash
node --test tests/infrastructure/infrastructure.test.mjs
```

```bash
node --test tests/resilience/resilience.test.mjs
```

## Known limits

- The tests sign in like a browser, but without one. The steps in the real browser were done by hand.
- The agents were not evaluated again. Three of their runbooks have changed, and the recorded cases still name `identity-service`.
