"""Adapter for the port ShopDatabase.

It signs in as the user `ams_mcp`, who may read the views `diagnostic_*` and the statistics of PostgreSQL, and
nothing else. Every service of the shop has its own schema and offers these views there. Their tables can change without
breaking this.
"""

from datetime import datetime
from typing import Any

import psycopg
from mcp.server.mcpserver.exceptions import ToolError
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from ams_mcp.ports import Rows

# %(start)s - (%(end)s - %(start)s) is the beginning of the period before, which has the same length.
BY_STATUS = """
SELECT status,
       count(*) FILTER (WHERE created_at >= %(start)s) AS during_the_incident,
       count(*) FILTER (WHERE created_at < %(start)s) AS before
FROM {view}
WHERE created_at BETWEEN %(start)s - (%(end)s - %(start)s) AND %(end)s
GROUP BY status ORDER BY status
"""
ORDERS = BY_STATUS.format(view="orders.diagnostic_orders")
PAYMENTS = BY_STATUS.format(view="payment.diagnostic_payments")

SERVICES_WITH_EVENTS = {
    "catalog-service": "catalog",
    "inventory-service": "inventory",
    "cart-service": "cart",
    "order-service": "orders",
    "payment-service": "payment",
}
WAITING_EVENTS = (
    "\nUNION ALL\n".join(
        f"""
SELECT '{service}' AS service, type, count(*) AS waiting,
       extract(epoch FROM now() - min(created_at))::int AS oldest_seconds
FROM {schema}.diagnostic_events WHERE published_at IS NULL GROUP BY type
"""
        for service, schema in SERVICES_WITH_EVENTS.items()
    )
    + "ORDER BY service, type"
)

CONNECTIONS = """
SELECT usename AS database_user, application_name AS application, state, count(*) AS connections,
       current_setting('max_connections')::int AS max_connections
FROM pg_stat_activity WHERE datname = current_database()
GROUP BY usename, application_name, state ORDER BY connections DESC LIMIT 20
"""

# Values in a statement can be personal data, so only the form of the statement is shown.
STATEMENT = "left(regexp_replace({table}.query, '''[^'']*''', '''?''', 'g'), 300)"

TRANSACTIONS = f"""
SELECT pid, usename AS database_user, application_name AS application, state,
       extract(epoch FROM now() - xact_start)::int AS open_seconds, {STATEMENT.format(table="activity")} AS statement
FROM pg_stat_activity AS activity
WHERE datname = current_database() AND xact_start IS NOT NULL AND pid <> pg_backend_pid()
ORDER BY xact_start LIMIT 10
"""

BLOCKERS = f"""
SELECT waiting.pid AS waiting_pid,
       extract(epoch FROM now() - waiting.query_start)::int AS waiting_seconds,
       {STATEMENT.format(table="waiting")} AS waiting_statement,
       holder.pid AS holder_pid, holder.usename AS holder_user, holder.application_name AS holder_application,
       holder.state AS holder_state,
       extract(epoch FROM now() - holder.xact_start)::int AS holder_open_seconds,
       {STATEMENT.format(table="holder")} AS holder_statement
FROM pg_stat_activity AS waiting
CROSS JOIN LATERAL unnest(pg_blocking_pids(waiting.pid)) AS blocking(pid)
JOIN pg_stat_activity AS holder ON holder.pid = blocking.pid
ORDER BY waiting_seconds DESC LIMIT 10
"""

TABLES = """
SELECT schemaname AS schema, relname AS table_name,
       pg_size_pretty(pg_total_relation_size(relid)) AS size, n_live_tup AS rows,
       n_dead_tup AS dead_rows, seq_scan AS full_scans, idx_scan AS index_scans,
       greatest(last_vacuum, last_autovacuum)::text AS last_cleanup
FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 20
"""


def create_pool(url: str) -> AsyncConnectionPool:
    """Works also while the database is down: the pool keeps trying in the background."""
    return AsyncConnectionPool(url, min_size=1, max_size=3, timeout=5, open=False, kwargs={"row_factory": dict_row})


class PostgresShopDatabase:
    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def orders(self, start: datetime, end: datetime) -> Rows:
        return await self.query(ORDERS, start=start, end=end)

    async def payments(self, start: datetime, end: datetime) -> Rows:
        return await self.query(PAYMENTS, start=start, end=end)

    async def waiting_events(self) -> Rows:
        return await self.query(WAITING_EVENTS)

    async def connections(self) -> Rows:
        return await self.query(CONNECTIONS)

    async def transactions(self) -> Rows:
        return await self.query(TRANSACTIONS)

    async def blockers(self) -> Rows:
        return await self.query(BLOCKERS)

    async def tables(self) -> Rows:
        return await self.query(TABLES)

    async def query(self, sql: str, **values: Any) -> Rows:
        try:
            async with self.pool.connection() as connection:
                return await (await connection.execute(sql, values)).fetchall()
        except psycopg.OperationalError as error:  # no connection, or longer than the 5 seconds of this user
            raise ToolError("The database of the shop does not answer. That is a finding, too.") from error
