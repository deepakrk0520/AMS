# P6-T02 - Login and Authentication

## Goal

Only AMS users get in, and each sees only what their role can use.

## How it works

1. The form sends email and password. The API calls the email `username`, because that is the name in
   the OAuth2 standard; `authService.js` translates it.
2. The answer is a token. It goes into `sessionStorage`, as in the shop, and is sent with every request.
3. `AuthContext` loads the user and offers `user`, `isOperator` and `isAdmin` to all components.
4. After the login, people land on the page they had asked for.

| Role | Sees in addition |
|---|---|
| VIEWER | nothing; can read everything except the audit log |
| OPERATOR | buttons to work on incidents, decide on actions, check services |
| ADMIN | audit log, forms to manage services |

Hiding a button only makes the pages easier to use. The API checks the role itself on each request.

If the API answers 401 later, the token has expired. The app then logs out and asks for a new login.

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/auth.test.jsx
```

## Known limits

- The session ends after 30 minutes, even while somebody is working, because the API has no way to
  renew a token (P5-T03). Text that has not been sent is lost.
- There is no page to manage users. Admins use `/users` at http://localhost:8000/docs.
- No "forgot password".
