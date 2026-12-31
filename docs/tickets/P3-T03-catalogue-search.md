# P3-T03 - Product Catalogue and Search

## Goal

Everyone can browse, search, filter and sort the products.

## Delivered

- Start page with product cards, search by name or SKU, a category filter, sorting
  by name or price, and pages.

## APIs used

`GET /products?search=&categoryId=&sort=&page=`, `GET /categories`.

## How it works

- `pages/Catalog.jsx` shows the filters and the product list.
- `components/CatalogFilters.jsx` writes each choice into the URL.
- The product list loads whatever the URL says.

```
/?search=head&categoryId=<id>&sort=price,asc&page=1
```

The URL is the only place that stores the filters. Reload, the back button and
sharing a link therefore work without extra code. A new filter returns to the first
page.

The catalogue uses `publicApi`, which sends no token. Otherwise an expired token
would make the backend refuse even public pages.

## Decisions

- **Search starts with Enter or the button,** not on every key press. That saves
  requests and code.
- **Letter tiles instead of pictures.** The backend stores no images.
- **Prices appear in Indian rupees.** The backend stores amounts without a
  currency. `utils/format.js` is the one place to change it.

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/catalog.test.jsx
```

## Out of scope

Product images, price ranges, suggestions while typing, and stock on the cards (the
list API does not contain it).
