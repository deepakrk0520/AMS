# P18-T06 - inventory-service with Reservations

## Goal

Never sell more than there is, even if requests are repeated or arrive in the wrong order.

## How it works

`PUT /internal/reservations/{orderId}` takes the stock for an order, all items or none. An event gives it back.

| What can happen | What protects |
|---|---|
| Two customers want the last piece | One SQL statement checks and takes: `... where quantity + :change >= 0` |
| The same request comes twice | The table `reservations` knows the order already |
| "Give back" arrives **before** "take" | The order is marked as `RELEASED`, and the late request gets 409 |
| Two orders with the same products block each other | Items are always taken in the same order |

The third row is easy to forget. It happens if `order-service` gives up after its time limit while the request is still on the way.

## Decisions

- **A reservation has no time limit here.** `order-service` ends each checkout for sure, and its event releases the stock.
- **A copy of the product name.** So the message "Only 2 of Blue Mug in stock" needs no other service.

## Known limits

- One warehouse.
- A very popular product is one row, and all orders for it wait for each other.
