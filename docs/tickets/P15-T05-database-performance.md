# P15-T05 - Database Performance Optimization

**Rule:** measure, change one thing, measure again. `pg_stat_statements` shows which statements take the most time in total. That is not always the slowest one: 10 ms is a lot if it happens 100 times per second.

## What the measurement showed

At 500 requests per second, four statements used almost the whole time of the database. All of them were about products:

| Statement | Reason |
|---|---|
| List of products | PostgreSQL read all 10,000 products and sorted them, to show 20 |
| Number of products | The query always contained the search, `LIKE '%%'` without a word |
| Search | A normal index knows how a word begins, but not what is in the middle |

## Changes

Migration `V13__indexes_for_load.sql`:

| Index | For |
|---|---|
| `products (name, id)` and `products (price)`, only active ones | Reading in the right order instead of sorting |
| Trigram indexes for name and SKU (`pg_trgm`) | Searching in the middle of a word |
| `orders (created_at)` and `orders (status, created_at)` | The list for admins: 300,000 orders were sorted to show 20 |

And one change in the code: without a search word, `ProductService` uses a query without `LIKE`. PostgreSQL can only use the index then.

## Before and after

Same computer, same load, the four runs directly after each other:

| | Before | After |
|---|---|---|
| **500 per second:** list, 95 % | 17 ms | **3 ms** |
| search, 95 % | 12 ms | 6 ms |
| list, average in the database | 10.5 ms | 1.1 ms |
| **1,000 per second:** answered requests | 66,718 | **81,444** |
| not even sent, because all users were waiting | 12,546 | 1,661 |
| list, 95 % | 1,050 ms | 386 ms |
| checkout, 95 % | 1,890 ms | 683 ms |
| **Orders for admins** (300,000 rows) | 21 ms | 0.04 ms |

The checkout became faster without a change: it no longer waits for a processor that is busy with sorting.

## Why not more indexes?

Each index makes writing slower and needs memory. For the order history of a customer, I expected to need one. The measurement showed 0.06 ms, because the unique index for the idempotency key begins with the customer. So there is none.

`ix_orders_status` was removed, because the new index begins with the same column.

## Known limits

- **Page 5,000 is slow.** `OFFSET` reads and throws away everything before it. *Keyset pagination* would solve that, but then nobody can jump to page 7.
- Counting all results of a search needs a millisecond here, and much more with millions of products. Large shops show "more than 1,000".
- On a large live table, `CREATE INDEX` blocks writing. There it has to be `CREATE INDEX CONCURRENTLY`, outside a transaction.
