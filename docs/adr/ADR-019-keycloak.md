# ADR-019: Keycloak Issues All Tokens

## Status

Accepted. Replaces the parts of [ADR-017](ADR-017-tokens-between-services.md) about who signs tokens, and how a logout works.

## Context

The shop had its own login: an endpoint that takes an email address and a password, and gives a token for 15 minutes. That worked, but had three gaps:

- No standard. Every further application would have needed its own login, and a second factor or "sign in with Google" would have been our own work.
- No refresh token, so people had to log in again after 15 minutes.
- Our pages and our services saw passwords. Code that never sees a password cannot lose one.

## Decision

**Keycloak 26 is the only program that signs tokens**, for people and for services. The own login, the password hashes and the private key are gone from our code.

| Who | How | Token contains |
|---|---|---|
| A person in the web shop | OpenID Connect, **authorization code with PKCE** | id, name, email, role |
| `order-service` | OAuth2 **client credentials** | scope `internal` |
| `customer-service` | client credentials | the right to manage accounts in Keycloak |

- An access token lives 5 minutes. A refresh token gets a new one, and **works only once**. If it comes a second time, somebody has stolen it, and Keycloak ends the session.
- Each service still checks each token itself, with the public key. It accepts only our issuer, and only tokens that are meant for our services (`aud`).
- Keycloak is behind the address of the web shop (`/realms/shopsphere`). So the browser talks to one address only, and the strict Content Security Policy can stay. The administration is not reachable there.
- Keycloak owns the account: email, password, role, blocked or not. `customer-service` owns name, phone number and addresses.

**Why also the tokens of the services?** With two issuers, each service would have to trust two keys and know two sets of rules. One issuer is less code, and one place to change a secret.

## Alternatives

| Alternative | Why not |
|---|---|
| Spring Authorization Server for people too | It is a library. Login pages, registration, lockout and a second factor would be our own code, and that is the code where mistakes hurt most |
| Auth0, AWS Cognito, Microsoft Entra | Nothing to operate, but it costs money for many users and does not run on a laptop |
| Tokens in the back end only (**Backend for Frontend**) | Safer: the browser gets only a cookie that no script can read. It needs a program with sessions in front of the gateway. The next step for a bank. For this shop, short tokens and a strict Content Security Policy are enough |
| Password grant: our own login form sends the password to Keycloak | Our pages would see passwords again. OAuth 2.1 has removed it, and our Keycloak refuses it |

## Consequences

- **A logout or a block does not end the current access token.** It works for up to 5 minutes more. Before, the gateway compared a version number in Redis and refused it at once. Every service would otherwise have to ask Keycloak for each request, and that is the bottleneck that signed tokens avoid. If this is not enough, Keycloak can tell the gateway about each logout (back-channel logout).
- One more program that is important: without Keycloak nobody can sign in, and a session ends when its token has to be renewed. On AWS, production gets two instances.
- It needs about 600 MB of memory.
- `customer-service` may change every account (`manage-users`), because Keycloak has no smaller standard role for blocking. A hijacked `customer-service` could make somebody an admin. Keycloak's fine-grained permissions could narrow that.
- The settings in `realm.json` are read only once, when Keycloak creates its data. Later changes are made in its administration.
