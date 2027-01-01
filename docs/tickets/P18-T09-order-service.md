# P18-T09 - order-service and the Checkout Saga

## Goal

A checkout across five services ends in exactly one of two ways: paid and ordered, or nothing has happened.

## The steps

| | Step | Service | Undone by |
|---|---|---|---|
| 1 | Note that a checkout is running | order | deleting the note |
| 2 | Read cart, address, prices | cart, identity, catalog | |
| 3 | Take the stock | inventory | `checkout.failed` |
| 4 | Save the order as `PENDING` | order | `PAYMENT_FAILED` |
| 5 | **Take the money** | payment | `checkout.failed` |
| 6 | Empty the cart, order is `PAID` | cart, order | never |

## Who decides how it ends?

A checkout can be ended by three: the request itself, an error, or `CheckoutRecovery`, which looks for checkouts older than five minutes. All of them must delete the
same row in `checkouts`. Only one can, so a checkout ends once.

The same row allows only one running checkout for each customer. So a double click buys nothing twice.

## If the service crashes

| Crash after | What `CheckoutRecovery` finds | Result |
|---|---|---|
| step 3 or 4 | no payment | undone, stock returned |
| step 5 | a payment | order completed, cart emptied by the event |

## Decisions

- **Orchestration.** One class shows the process from top to bottom. [ADR-005](../adr/ADR-005-checkout-saga.md)
- **Steps forward are calls, steps back are events.** The customer waits for the first. The second must arrive even if the other service is down.
- **The order keeps copies** of address, names and prices. An invoice must not change when a product gets a new name.

## Known limits

- After a crash, the customer has to wait up to six minutes before the next checkout.
- If one of the five services is away, nobody can buy. That is the price of a synchronous checkout. The alternative is "We have received your order" and an email later.
