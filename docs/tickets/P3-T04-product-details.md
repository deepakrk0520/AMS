# P3-T04 - Product Details

## Goal

Show one product and let customers put it in the cart.

## Delivered

- Page with name, category, price, description, SKU and stock.
- Quantity field and "Add to cart" for signed-in people.
- "Log in to buy" for visitors, which leads back to the product.
- "Out of stock" instead of the form when nothing is left.

## APIs used

`GET /products/{id}`, `GET /products/{id}/availability`, `POST /cart/items`.

## How it works

| File | Role |
|---|---|
| `pages/ProductDetails.jsx` | Loads and shows the product |
| `components/AddToCart.jsx` | Loads the stock and shows the form |

They load separately, so the description appears even if the stock takes longer.
The quantity field allows at most what is in stock, and never more than 99.

An unknown or hidden product shows the backend's message, such as `Product ... was
not found`.

## Known limits

The limit applies to one click. Adding twice can put more into the cart than there
is in stock; checkout then says so (P2-T06).

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/catalog.test.jsx
```

## Out of scope

Reviews, related products and variants.
