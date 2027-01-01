# P18-T07 - cart-service

## Goal

A cart that works even if the catalogue is away.

## How it works

`cart-service` has its own small table `products`: name, price and status. The event `product.changed` keeps it up to date. So showing a cart needs no other service.

After a purchase, the items are removed **twice on purpose**: `order-service` calls directly, so the cart is empty at once, and the event `order.placed` does it again
in case the call did not get through. The table `purchases` lets each order count only once.

Only what was bought is removed. If the customer adds something during the checkout, it stays.

## Decisions

- **PostgreSQL**, not Redis. People expect to find their cart tomorrow.
- **The price in the cart is a copy.** The checkout asks `catalog-service` for the real one.
- **A product that the cart does not know yet** gets 404 for a moment after it was created. Asking the catalogue would bring back the dependency that was just removed.

## Known limits

- The customer is not told if a price has changed between cart and checkout.
