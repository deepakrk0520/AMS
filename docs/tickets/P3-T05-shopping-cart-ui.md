# P3-T05 - Shopping Cart UI

## Goal

See and change the cart, with a total that is always right.

## Delivered

- Cart page with plus, minus and remove for each product.
- Item count in the header, updated on every change.
- A clear notice when a product is no longer sold.

## APIs used

`GET /cart`, `POST /cart/items`, `PUT /cart/items/{productId}`,
`DELETE /cart/items/{productId}`.

## How it works

`context/CartContext.jsx` holds the cart once for the whole app. The header, product,
cart and checkout pages read it with `useCart()`.

The backend answers every change with the complete new cart, which replaces the old
one. The frontend calculates no prices or totals, so both sides cannot disagree.

| File | Role |
|---|---|
| `pages/Cart.jsx` | List, total and the way to checkout |
| `components/CartLine.jsx` | One product with its buttons |
| `components/EmptyCart.jsx` | Also used by checkout |

If a product was hidden after it was added, its line says "No longer available" and
the checkout button is replaced by a hint to remove it.

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/checkout.test.jsx
```

## Out of scope

A cart for visitors who are not signed in, and saving items for later. Neither
exists in the backend.
