# P3-T07 - Order History and Tracking

## Goal

Customers find their orders, see how far they are, and can cancel in time.

## Delivered

- Order list, newest first, with status, date, total and pages.
- Order page with a progress bar, items, address and payment.
- Cancel button for orders that have not shipped.

## APIs used

`GET /orders`, `GET /orders/{id}`, `GET /orders/{id}/payment`,
`POST /orders/{id}/cancel`.

## How it works

| File | Role |
|---|---|
| `pages/Orders.jsx` | The list |
| `pages/OrderDetails.jsx` | One order |
| `components/OrderTracking.jsx` | PAID, SHIPPED, DELIVERED |
| `components/PaymentStatus.jsx` | Loads and shows the payment |
| `components/StatusBadge.jsx` | Coloured status |

The cancel button appears only while the status is `PAID`. The backend enforces the
same rule. After cancelling, the page shows `CANCELLED` and the payment
`REFUND PENDING`, and after reloading `REFUNDED`. An order whose payment failed shows `PAYMENT FAILED` and
"Nothing was charged".

Names, prices and the address come from the order itself, so they show what was
valid when it was placed.

## Known limits

- The page does not refresh by itself when the status changes.
- There is no screen yet to mark an order as shipped or delivered. The backend can
  do it: `PATCH /admin/orders/{id}/status` (P2-T05).

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/account.test.jsx
```

## Out of scope

Parcel tracking numbers, invoices, returns, and email notifications.
