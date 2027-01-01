# DatabasePoolExhausted: requests wait for a database connection

## Symptoms

The alert `DatabasePoolExhausted` fires, and `hikaricp_connections_pending` is above 0. The service in the alert logs `Connection is not available, request
timed out`. The processor is often **idle**, because all requests only wait. `SlowResponses` usually comes with it.

## Checks

1. Compare `hikaricp_connections_active` with `hikaricp_connections_max` for the service in the alert. If both are equal, all connections are in use.
2. Who blocks whom? Search the logs of `postgres` for `still waiting for` and `Process holding the lock`. Agents have the tools
   `database_blockers` and `database_transactions`. People can ask the database:
   `SELECT pid, state, now() - xact_start AS age, query FROM pg_stat_activity WHERE xact_start IS NOT NULL ORDER BY age DESC;`
3. Is one transaction much older than the others? Reports and manual sessions (`idle in transaction`) are the usual reason.
   The database user of a connection is the name of its service.
4. No old transaction? Then look for a slow statement that many requests use.

## Solutions

- Stop the transaction that blocks the others: `SELECT pg_cancel_backend(<pid>);`. If that does not help, use `pg_terminate_backend(<pid>)`.
  Risk: MEDIUM. The work of this one transaction is undone. Ask its owner first if possible.
- Move reports to the night or to a copy of the database.

Do not make the pool bigger as a first step. More connections then wait for the same lock. Restarting the service helps only
until the pool is full again.
