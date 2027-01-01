# P19-T03 - Login in the Web Shop

## Goal

The pages never see a password, and people stay signed in while they use the shop.

## The way of a login

```mermaid
sequenceDiagram
  participant B as Browser (shop)
  participant K as Keycloak
  B->>B: invent a secret, calculate its hash
  B->>K: open the login page, with the hash
  K->>K: the person enters the password
  K-->>B: back to /signed-in, with a code
  B->>K: code + the secret
  K->>K: does the hash fit?
  K-->>B: access token, refresh token
  B->>B: open the page the person wanted
```

**What PKCE does:** the code comes back in the address, where others might see it, for example in a log. Without the secret it is worthless, and the secret has never left the tab.

## The files

| File | Job |
|---|---|
| `services/session.js` | Everything about tokens: settings, `getToken()` |
| `context/AuthContext.jsx` | `useAuth()`: who is signed in, `login`, `signUp`, `logout` |
| `pages/Login.jsx` | "Please log in", shown in place of a page that needs it |
| `routes/ProtectedRoute.jsx` | Shows the page, or `Login` |

The protocol itself is done by the library `oidc-client-ts`, with `react-oidc-context` for React. Security protocols should not be written by hand.

## Renewing a token

`getToken()` is asked before each request. If the token ends within 30 seconds, it gets a new one first.

**Several requests share one renewal.** A page often sends three requests at once. A refresh token works only once, so three renewals would look like a theft, and Keycloak would end the session. A test checks that only one is sent.

*Alternative:* a timer that renews the token all the time. Then a forgotten tab would stay signed in forever.

## Logging out

The browser goes to Keycloak, which ends the session there, and comes back. Deleting the token only in the browser would not be a logout: the next click on "Log in" would work without a password.

## Two bugs that only a real browser found

All tests with simulated answers were green, and the login did not work.

1. **The port was missing.** nginx did not tell Keycloak the port of the shop. Keycloak answered with `http://localhost/...`, and the Content Security Policy of our own page blocked the request.
2. **The code went to the wrong place.** Keycloak first came back to the start page. The product list takes its filters from the address, so it sent the login code to our API, and into its logs. Now `/signed-in` is an address of its own that shows nothing.

The system test now checks the addresses that Keycloak gives to the browser.

## Verify

```bash
cd frontend/shopsphere-web && npm test
```

## Known limits

- The tokens are in `sessionStorage`. A script of an attacker in the page could read them. The Content Security Policy makes that hard, and the tokens are short. Nothing in the browser would be safer: a [Backend for Frontend](../adr/ADR-019-keycloak.md#alternatives).
- A second tab has its own session in the browser. "Log in" there needs no password, because Keycloak still knows the person.
