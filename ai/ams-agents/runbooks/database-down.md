# DatabaseDown: PostgreSQL cannot be reached

## Symptoms

The alert `DatabaseDown` fires, and `pg_up` is 0. Nearly every request of the shop fails with 500. `ServiceDown`, `HighErrorRate` and
`DatabasePoolExhausted` often follow as consequences.

## Checks

All services use the same PostgreSQL server, each with its own schema, so all of them are affected.

1. Is the container `postgres` running and healthy? `docker compose ps postgres`
2. Search the logs of `postgres` for `PANIC`, `FATAL` and `No space left on device`.
3. Is the disk full? `docker system df` and `df -h`
4. Are all connections in use? The log then says `too many clients already`, and PostgreSQL itself is still running.

## Solutions

- It was stopped: start it with `docker compose start postgres`. Risk: LOW.
- The disk is full: make space outside of the data directory, for example with old Docker images, then start PostgreSQL. **Never delete files
  in the data directory, also not in `pg_wal`.** That destroys the database.
- Too many clients: find out who holds the connections, in `pg_stat_activity`. Restarting PostgreSQL helps only for a moment.

After the start, PostgreSQL repairs itself from its log. That can take some minutes. Do not interrupt it.
