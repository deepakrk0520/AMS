# shopsphere-web

React (JavaScript) + Vite frontend for ShopSphere: shop, cart, checkout, orders,
account and administration.

## Run

```bash
cp .env.example .env        # then adjust VITE_API_BASE_URL if needed
npm install
npm run dev                 # http://localhost:5173
npm run build               # production build into dist/
npm run preview
npm test                    # tests, no backend needed
```

The backend must be running. The pages talk only to the gateway (`backend/gateway`, port 8080).

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8080` | Backend origin. The client appends `/api/v1`. Baked in at build time. |

**CORS:** the browser origin of this app must be allowed by the backend. Set
`CORS_ALLOWED_ORIGINS=http://localhost:5173` in the backend environment
(root `.env`). Without it the browser blocks every API call.

## Structure

```
src/
  App.jsx      all routes
  pages/       one component per URL (admin/ for administrators)
  components/  building blocks for the pages
  hooks/       useFetch (load data), useAction (save and delete)
  context/     AuthContext (who is signed in), CartContext (the cart)
  services/    every request to the backend
  utils/       money and date formatting
  test/        tests
```

New to React? Read [docs/react-guide.md](docs/react-guide.md). The tickets P3-T01 to
P3-T09 in the repository's `docs/tickets` describe each feature.

## Authentication and token storage

The backend returns a JWT in the login response body and does not use cookies,
so the token is stored in **`sessionStorage`**. It survives a refresh and is
cleared when the tab closes. Consequence: any injected script (XSS) can read
it, so avoid `dangerouslySetInnerHTML` and untrusted scripts. Passwords are
never stored, and tokens are never logged. Moving to an HttpOnly cookie would
need a backend change and is out of scope.

On startup a stored token is validated with `GET /auth/me`. A 401 on a request
that carried a token clears the session; the next protected navigation sends
the user to `/login`. Authorization is enforced by the backend only; the UI
just hides what the user cannot use.
