# ADR-017: Signed Tokens, Checked by Each Service

## Status

Accepted. Since [ADR-019](ADR-019-keycloak.md), Keycloak signs the tokens instead of `identity-service`, and a logout works differently. That each service checks
tokens itself, and has a token of its own, is unchanged.

## Context

Seven programs must know who is calling. If each of them had to ask `identity-service`, it would be the slowest and most fragile point. If only the gateway checked, one program inside the network that gets hijacked could do anything.

## Decision

- `identity-service` signs tokens with a private RSA key (RS256). Only this service has it.
- All others fetch the public key from `/oauth2/jwks` and check each token themselves (**zero trust**). They can check tokens, but not make any.
- `order-service` calls others with its own token, which it gets with its own password (OAuth2 **client credentials**). Such a token has the scope `internal` and no role, so it opens only `/internal/...`. The token of a customer or an admin never opens these paths.
- A logout raises the version number of the customer. The gateway compares it with the number in the token. The number is in Redis.

## Alternatives

- *One shared secret (HS256)*: every service that can check a token could also make one.
- *Passing the token of the customer on*: then a customer could use the internal paths, and background jobs would have no token.
- *mTLS with a service mesh*: proves the identity of the program and encrypts the network. Right for a large platform, and much to operate.
- *Keycloak*: a good choice in a company. Here the service should show how it works.

## Consequences

- Services check tokens without a network call, also while `identity-service` is away.
- A token that was ended still works **inside** the network until it expires, after at most 15 minutes. The gateway refuses it at once. If Redis is away, the gateway accepts it: selling is more important here than an immediate logout.
- Messages inside the network are not encrypted. On AWS, the network is private. TLS between the services would be the next step.
- ~~All services share one RabbitMQ user.~~ Solved: each has its own login, which can send only its own events ([P19-T04](../tickets/P19-T04-rabbitmq-logins.md)).
- ~~The login is an own endpoint, and no OpenID Connect.~~ Solved with Keycloak ([ADR-019](ADR-019-keycloak.md)).
