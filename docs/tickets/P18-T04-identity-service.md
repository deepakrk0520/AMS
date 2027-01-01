# P18-T04 - identity-service and Tokens

> **Changed in Phase 19:** Keycloak signs the tokens, and this service is now `customer-service`. See [P19-T02](P19-T02-customer-service.md).

## Goal

One service knows who people are. All others can trust its word without asking.

## How it works

1. A customer logs in. `identity-service` signs a token with its private key.
2. The token contains the id, the role and a version number. No name and no email.
3. Each service fetches the public key once and checks tokens itself.

`order-service` also signs in, with its own password, and gets a token with the scope `internal`.

| Token of | Opens |
|---|---|
| a customer | their own data |
| an admin | also `/admin` |
| a service | only `/internal` |

`EndpointRulesTest` checks these three rows for each endpoint of each service.

## Logout

A signed token cannot be called back. So each user has a version number, which a logout raises. `identity-service` writes the new number to Redis, and the gateway
refuses older tokens. If Redis is away, the logout is refused with 503: nobody may believe that it has worked when it has not.

## Decisions

- **RS256**, not a shared secret. With a shared secret, each of the services could make itself an admin.
- **Spring Authorization Server** for the tokens of services: the standard (OAuth2 client credentials) instead of an own invention.
- The login itself stays simple: email and password, and no OAuth2 pages.

## Known limits

- One key at a time. Changing it ends all sessions. A proper change would publish two public keys for a while.
- No refresh token: after 15 minutes people log in again.

Decision: [ADR-017](../adr/ADR-017-tokens-between-services.md)
