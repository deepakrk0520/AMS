# P19-T01 - Keycloak as Identity Provider

## Goal

Login, sign-up, passwords and tokens are the job of a program that is made for it, and not of our own code.

## How it works

`infrastructure/keycloak` contains everything: a small `Dockerfile` and `realm.json`, the settings that Keycloak reads at its first start.

A **realm** is a closed world of users and applications. Ours has three applications ("clients"):

| Client | Is | May |
|---|---|---|
| `shopsphere-web` | The pages in the browser. A browser cannot keep a secret, so it has none and must use PKCE | sign people in |
| `order-service` | A service with a secret | get a token with the scope `internal` |
| `customer-service` | A service with a secret | block and unblock accounts |

| Setting | Value | Why |
|---|---|---|
| Access token | 5 minutes | It cannot be called back, so it is short |
| Refresh token | works once | A copy is noticed |
| Session | ends after 30 minutes without use, or after 10 hours | Nobody stays signed in on a strange computer |
| Five wrong passwords | the account waits, each time longer | Guessing takes too long |
| Passwords | at least 8 characters, hashed with Argon2 | Keycloak's default, and better than the BCrypt of before |
| Return address | exactly one | A token cannot be sent to another website |

## One address for the browser

nginx passes `/realms/shopsphere` and `/resources` on to Keycloak. So the login pages have the same address as the shop.

- The Content Security Policy can still forbid every other address.
- `/admin` and the realm `master` are **not** passed on. The administration is only at http://localhost:8180, on your own computer.
- nginx allows 10 attempts per minute and address for the login and the sign-up.

Inside Docker, the services use `http://keycloak:8080`. The tokens still contain the address of the shop, because `KC_HOSTNAME` is fixed (`SHOP_URL`).

## Become an admin

Nobody can do that through the shop. In the administration of Keycloak: realm *shopsphere*, *Users*, choose the user, *Role mapping*, *Assign role*, `ADMIN`. Then sign in again.

## Known limits

- **Email addresses are not checked**, because there is no mail server. So "forgot password" does not work either. Both are settings in Keycloak, once there is one.
- No second factor. Also a setting, for example only for admins.
- "Sign in with Google" would be a further setting plus an account at Google. Not done.
- `SHOP_URL` and the two secrets are read only when Keycloak creates its data. Later they are changed in its administration.
- The login pages have Keycloak's look and not that of the shop.

Decision and alternatives: [ADR-019](../adr/ADR-019-keycloak.md)
