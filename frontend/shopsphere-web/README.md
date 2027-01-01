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

## Login

Keycloak does the login, with OpenID Connect and PKCE. `services/session.js` has everything about tokens, and components ask `useAuth()`.
How it works and why: [P19-T03](../../docs/tickets/P19-T03-web-login.md).

For `npm run dev`, Keycloak must know this address: set `SHOP_URL=http://localhost:5173` in the `.env` of the repository **before** its first start.
Vite passes `/realms` and `/resources` on to Keycloak at port 8180, as nginx does in the container.

The tokens are in `sessionStorage`. Every script on the page can read them, so avoid `dangerouslySetInnerHTML` and scripts from strangers.
Only the backend decides what somebody may do. The pages just hide what the user cannot use.
