# P3-T08 - Admin Product and Inventory Screens

## Goal

Admins run the catalogue and the stock without calling the API by hand.

## Delivered

- **Products:** list including hidden ones, create, edit, hide and show.
- **Categories:** add and delete. Every product needs one, so this belongs here.
- **Inventory:** stock list, receive or write off stock, reorder level, and a "only
  low stock" filter.

## APIs used

`/admin/products`, `/admin/categories`, `/admin/inventory` and `GET /categories`; see
the [API reference](../api/shopsphere-api.md).

## How it works

| File | Role |
|---|---|
| `pages/admin/AdminLayout.jsx` | The three tabs |
| `pages/admin/AdminProducts.jsx` | List, and which product is being edited |
| `components/admin/ProductForm.jsx` | One form for new and existing products |
| `components/admin/ProductRow.jsx`, `InventoryRow.jsx` | One table row with its buttons |
| `pages/admin/AdminCategories.jsx`, `AdminInventory.jsx` | The other two tabs |

After every change the list loads again, so it shows what the backend stored.

Stock is changed by a difference: `10` receives ten, `-2` writes off two. The backend
refuses to go below zero, and the row shows its message.

## Becoming an admin

Registration always creates customers. Promote a user in the local database, then
sign in again:

```bash
docker exec shopsphere-postgres psql -U shopsphere -d shopsphere \
  -c "UPDATE users SET role = 'ADMIN' WHERE email = 'you@example.com'"
```

## Security

Customers who open an admin address see "Page not found". That is only convenience:
the backend refuses admin requests from anyone without the role.

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/admin.test.jsx
```

## Out of scope

Screens for orders and customers (the backend has the APIs), renaming categories,
searching in the product list, and image upload.
