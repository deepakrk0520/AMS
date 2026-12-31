# P3-T01 - Application Layout and Navigation

## Goal

One frame for all pages, and a menu that fits the person using it.

## Delivered

- Routes for the shop, cart, orders, account and admin area.
- A header that shows different links to visitors, customers and admins, with the
  number of items in the cart.
- Shared building blocks used by all later tickets.
- React 19, React Router 7 and a current Axios.
- A [React guide](../../frontend/shopsphere-web/docs/react-guide.md) for newcomers.

## Routes

| Path | Page | Who |
|---|---|---|
| `/` | Shop (catalogue) | everyone |
| `/products/:id` | Product details | everyone |
| `/login`, `/register` | Sign in, sign up | signed out |
| `/cart`, `/checkout` | Cart, checkout | signed in |
| `/orders`, `/orders/:id` | Order list, order details | signed in |
| `/account` | Profile and addresses | signed in |
| `/admin/products`, `/admin/categories`, `/admin/inventory` | Administration | ADMIN |
| anything else | Page not found | everyone |

The shop is now the start page. The Phase 1 pages `Home` and `Dashboard` were
placeholders and are gone; `Account` shows the profile instead.

## How it works

- `App.jsx` lists all routes. `Layout.jsx` puts the header and footer around them.
- `routes/ProtectedRoute.jsx` holds three guards: signed in, admin, signed out.
  They only improve the experience. The backend checks every request itself.
- `hooks/useFetch.js` loads data; `hooks/useAction.js` runs saves and deletes.
  Together they handle waiting and errors, so pages do not repeat that code.

| Component | Purpose |
|---|---|
| `LoadingOrError` | Shown while data is missing |
| `Alert`, `SuccessMessage` | Messages, announced by screen readers |
| `FormField`, `SelectField` | Label plus input or drop-down |
| `Pagination` | Previous / next, stored in the URL |

## Decisions

- **Upgraded libraries.** `npm audit` reported a high-severity problem in React
  Router 6 that is fixed only in version 7. React 19 came along; it also allows
  the `<title>` tags inside pages.
- **Vite stays at 6.** Newer major versions need a newer Node.js than the 20.18.1
  in the Jenkins image.
- **No UI or data library.** Two small hooks are enough and easy to read.

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/auth.test.jsx
```

## Out of scope

Dark mode, translations, and a frontend container.

## Later changes

`ErrorBoundary` shows a message instead of a blank page when a page crashes. The admin pages are loaded only
when somebody opens them (`lazy` in `App.jsx`).
