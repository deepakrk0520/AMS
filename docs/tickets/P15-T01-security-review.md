# P15-T01 - Application Security Review

> **Changed in Phase 19:** findings 1 to 3 are solved in another way now. Keycloak ends the session and locks accounts, tokens live 5 minutes instead of 15, and the role is
> read from the token again. So a blocked admin stays admin for up to 5 minutes. See [P19-T01](P19-T01-keycloak.md).

I went through both APIs, both websites, the containers and the dependencies with one question: what would an attacker try first?

## Findings

| # | Finding | Risk | Now |
|---|---|---|---|
| 1 | Logging out only deleted the token in the browser. A stolen token worked until it expired | High | `POST /auth/logout` ends all sessions of the user |
| 2 | The role was read from the token. A blocked admin stayed admin until the token expired | High | The API reads the user from the database in each request |
| 3 | Nothing stopped somebody from trying thousands of passwords | High | nginx: 10 logins per minute and address, then 429 |
| 4 | All ports of Docker Compose were open to the whole network, also PostgreSQL and Redis | High | Only this computer can reach them (`127.0.0.1`) |
| 5 | The websites sent no security headers | Medium | Content Security Policy, `nosniff`, `Referrer-Policy` |
| 6 | Node 20 gets no security updates any more | Medium | Node 24 |
| 7 | The Java libraries of the shop API had 24 known security holes rated high or critical | High | Newer versions of Tomcat, Jackson, Netty and the drivers. See below |
| 8 | jsdom had known vulnerabilities (only used in tests) | Low | Updated. `npm audit` finds nothing |

`pip-audit` finds nothing in the two Python projects.

## Old libraries in the shop

Spring Boot 3.5.16 is the last free version of its line. So nobody updates its libraries for us any more. `pom.xml` now sets five versions by hand.

| Known holes in Java libraries (Trivy, 31 December 2026) | Before | After |
|---|---|---|
| Critical | 10 | 3 |
| High | 14 | 2 |

The last five are in Spring Framework 6.2 and are fixed only in version 7. The three critical ones concern parts that the shop does not use: `XsltView` and server-sent events.

The websites got a newer nginx image for the same reason.

The new stage *Image Scan* in Jenkins looks for critical holes in each build. An exception needs a reason in `.trivyignore`.

**This is a repair, not a solution.** The next hole in Spring itself will not be fixed for free. The project stays on Spring Boot 3.5 on purpose. That is fine for a system on one computer, but not for a shop on the internet.

## How logging out works

A JWT cannot be taken back, because the server does not store it. So each user has a number, `token_version`, and each token contains it:

```
Login           -> token with "ver": 3
Logout          -> users.token_version = 4
Next request    -> 3 is not 4 -> 401
```

| Alternative | Why not |
|---|---|
| List of refused tokens in Redis | If Redis is away, refused tokens work again |
| Short tokens with refresh tokens | Better for very many users. More code in the API and in both websites |
| Sessions on the server | Simple as well, but the tokens already exist |

**Price:** one more query per request, by a unique index. The load test measured 0.02 ms for it.

**Consequence:** logging out on the phone also logs out the laptop.

## Limits for logins

They are in nginx and not in the API, because nginx refuses a request before it costs a password hash. That is on purpose slow, so many logins are also an attack on the processor.

Somebody with many addresses is not stopped by this. That needs a web application firewall, which costs money.

## Verify

```bash
node --test tests/infrastructure/infrastructure.test.mjs   # headers and 429
cd backend && ./mvnw test -Dtest='EndpointRulesTest,TokenTest,GatewaySecurityTest' -Dsurefire.failIfNoSpecifiedTests=false
```

## Known limits

- This is a review by the author of the code. A penetration test by somebody else would find more.
- The tokens are in the `sessionStorage` of the browser. A script of an attacker in the page could read them. The Content Security Policy makes that difficult.
- There is no second factor and no way to reset a password.
