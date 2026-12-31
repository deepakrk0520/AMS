# P3-T06 - Checkout and Payment UI

## Goal

Turn the cart into an order with an address and a (simulated) payment.

## Delivered

- Checkout page: order summary, delivery address, test cards, pay button.
- Customers without an address enter one right there.
- After paying, the order page opens with a thank-you message.

## APIs used

`GET|POST /customers/me/addresses`, `POST /checkout`.

## How it works

| File | Role |
|---|---|
| `pages/Checkout.jsx` | Loads cart and addresses, chooses what to show |
| `components/OrderSummary.jsx` | What is being bought |
| `components/PaymentForm.jsx` | Address, test card, pay button |

**Test cards.** The backend simulates payments, and no money moves. Each choice sends
a token with a fixed outcome: success, declined, or insufficient funds. The page says
that the payment is simulated.

**Never paying twice.** `PaymentForm` creates one idempotency key when it opens and
sends it with every attempt. If the answer to a payment gets lost, paying again
returns the same order (P2-T06). While a payment runs, the button is disabled.

**Problems** such as a declined card or missing stock appear above the button. The
cart and the choices stay as they were, so the customer can try again.

## Known limits

`crypto.randomUUID()` works only on `localhost` or over HTTPS. That is a browser rule.

## Verify

```bash
cd frontend/shopsphere-web
npm install
npx vitest run src/test/checkout.test.jsx
```

## Out of scope

Real card entry, vouchers, and shipping options.
