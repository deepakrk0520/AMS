# P3-T02 - Authentication Screens

> **Changed in Phase 19:** the login and sign-up forms are pages of Keycloak now. The account page is the same. See [P19-T03](P19-T03-web-login.md).

## Goal

Sign up, sign in, sign out, and manage the own account.

## Delivered

- Login and registration, rewritten in a shorter form with the shared hooks.
- After signing in, people return to the page they wanted.
- Account page: edit the profile, add and remove addresses.

## APIs used

`POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `GET|PUT /customers/me`,
`GET|POST /customers/me/addresses`, `DELETE /customers/me/addresses/{id}`.

## How it works

| File | Role |
|---|---|
| `services/tokenStorage.js` | Keeps the token in `sessionStorage` |
| `services/api.js` | Adds the token to requests; reports an expired session |
| `context/AuthContext.jsx` | Knows the user; offers `login`, `logout`, `refreshUser` |
| `pages/Login.jsx`, `Register.jsx`, `Account.jsx` | The screens |
| `components/ProfileForm.jsx`, `AddressBook.jsx`, `AddressForm.jsx` | Parts of the account page |

**Returning to the wanted page:** the guard sends a visitor to `/login` and
remembers the address in `state.from`. After login, `PublicOnlyRoute` sees a
signed-in user and goes there. The login page itself does not navigate.

**Checking input:** the browser checks `required`, `type="email"` and `minLength`.
The backend checks everything again, and its message is shown on the page.

**Expired session:** if a request with a token gets a 401, the user is signed out
and the guard shows the login page.

## Changes to Phase 1 code

- `AuthContext` is much shorter; the token handling moved to `tokenStorage.js`.
- Hand-written validation gave way to the browser's.
- Wrong credentials now show the backend's text, "Invalid credentials".

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/auth.test.jsx account.test.jsx
```

## Known limits

The token lasts 15 minutes by default and cannot be renewed, so people have to sign
in again after that. `JWT_EXPIRATION` in the backend changes the duration.

## Out of scope

Password reset, changing the email or password, and editing an address (remove it
and add a new one; orders keep their own copy).
