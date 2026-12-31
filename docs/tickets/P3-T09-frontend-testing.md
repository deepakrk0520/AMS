# P3-T09 - Frontend Integration and Testing

## Goal

Automatic tests for the screens, and proof that they work with the real backend.

## Result

- 25 tests pass in about two seconds.
- `npm run build` succeeds.
- The complete journey worked in a real browser against the real backend.
- Not run on Node.js 20.18.1, the version in the Jenkins image. The tests ran on Node.js
  24. No package in the lock file rules out 20.18.1.

| Test file | Tests | Covers |
|---|---|---|
| `auth.test.jsx` | 7 | Login and return, wrong password, sign-up, logout, expired session, admin guard |
| `catalog.test.jsx` | 6 | Filters, pages, product to cart, visitor, out of stock, not found |
| `checkout.test.jsx` | 4 | Cart changes, unavailable product, declined card and retry, first address |
| `account.test.jsx` | 4 | Orders, cancel and refund, shipped order, profile |
| `admin.test.jsx` | 4 | Create, edit, hide, stock changes, category in use |

## How the tests work

Each test opens the whole app at an address and acts like a person: it finds things by
their label or text, types and clicks. It does not look inside components, so the code
can be rewritten without changing the tests.

```jsx
const user = openAppAs(customer, '/orders/o1')
await user.click(await screen.findByRole('button', { name: 'Cancel order' }))
expect(await screen.findByText('REFUNDED (sim_1)')).toBeVisible()
```

| Tool | Purpose |
|---|---|
| Vitest | Runs the tests; uses the Vite configuration |
| Testing Library | Finds elements and simulates a user |
| MSW | Plays the backend, so no server is needed |
| jsdom | Plays the browser |

`src/test/server.js` contains the pretend backend with its sample data. A test
replaces single answers with `server.use(...)`.

## Commands

```bash
cd frontend/shopsphere-web
npm install
npm test              # once
npm run test:watch    # again after every change
```

## Jenkins

The pipeline already runs `npm test` when a test script exists (P1-T10). It exists now,
so the "Frontend Tests" stage is active without a change. The pipeline itself was not
run for this ticket.

## Checked in a browser

With the backend on a throwaway database: sign in as admin, add a category and two
products, receive stock; then as a new customer sign up, sign in, filter and sort, add
to the cart, enter an address, get a declined payment, pay successfully, cancel the
order and see the refund. The start page was also checked at phone size.

To try it yourself:

```bash
docker compose up -d postgres redis
cd backend/shopsphere-api
set -a; . ../../.env; set +a
CORS_ALLOWED_ORIGINS=http://localhost:5173 ./mvnw spring-boot:run

# in a second terminal
cd frontend/shopsphere-web
npm install && npm run dev      # http://localhost:5173
```

The backend must run the Phase 2 code. An older `shopsphere-api` container has to be
rebuilt first: `docker compose --profile app up -d --build api`.

## Notes

- `npm audit --omit=dev` reports nothing for the libraries that reach the browser.
  jsdom, used only by the tests, has an open report. Its fix needs a newer Node.js
  than the Jenkins image has.

## Out of scope

Automated browser tests, visual comparison, and ESLint.
