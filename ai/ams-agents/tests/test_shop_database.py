"""The questions to the shop's database, with a real PostgreSQL, the real views and the real rights."""

import asyncio
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from mcp.server.mcpserver.exceptions import ToolError
from testcontainers.community.postgres import PostgresContainer

from ams_mcp.adapters.shop_database import PostgresShopDatabase, create_pool

ROOT = Path("../..")  # the tests start in ai/ams-agents
MIGRATIONS = ROOT / "backend/shopsphere-api/src/main/resources/db/migration"
NOW = datetime.now(UTC)
START, END = NOW - timedelta(hours=1), NOW

pytestmark = pytest.mark.skipif(
    not MIGRATIONS.exists() or "TEST_DATABASE_URL" in os.environ,
    reason="Needs Docker and the migrations of the shop, so it does not run in the Docker image",
)


@pytest.fixture(scope="module")
def owner():
    """The address of a database with the tables of the shop, for the user who may do everything."""
    script = ROOT / "infrastructure/docker/create-mcp-user.sh"
    with PostgresContainer("postgres:16-alpine", driver=None) as postgres:
        url = postgres.get_connection_url()
        with psycopg.connect(url) as connection:
            for file in sorted(MIGRATIONS.glob("V*.sql"), key=lambda file: int(file.name[1:].partition("__")[0])):
                connection.execute(file.read_text())
        container = postgres.get_wrapped_container().id
        environment = [f"PGUSER={postgres.username}", f"PGDATABASE={postgres.dbname}", "MCP_DB_PASSWORD=secret"]
        options = [part for variable in environment for part in ("-e", variable)]
        for _ in range(2):  # the second time must not fail
            command = ["docker", "exec", "-i", *options, container, "sh"]
            subprocess.run(command, input=script.read_bytes(), check=True)
        yield url


@pytest.fixture
def ask(owner):
    address = psycopg.conninfo.make_conninfo(owner, user="ams_mcp", password="secret")

    async def run(question):
        async with create_pool(address) as pool:
            return await question(PostgresShopDatabase(pool))

    return lambda question: asyncio.run(run(question))


def test_orders_are_compared_with_the_time_before(owner, ask):
    with psycopg.connect(owner) as connection:
        connection.execute("SET session_replication_role = replica")  # without customers
        for minutes, status in [(10, "PAYMENT_FAILED"), (20, "PAYMENT_FAILED"), (70, "PAID"), (900, "PAID")]:
            connection.execute(
                """INSERT INTO orders (id, customer_id, status, total, line1, city, state, postal_code, country,
                                       created_at, updated_at, version)
                   VALUES (gen_random_uuid(), gen_random_uuid(), %s, 1, '', '', '', '', '', %s, now(), 0)""",
                [status, NOW - timedelta(minutes=minutes)],
            )
    assert ask(lambda database: database.orders(START, END)) == [
        {"status": "PAID", "during_the_incident": 0, "before": 1},
        {"status": "PAYMENT_FAILED", "during_the_incident": 2, "before": 0},
    ]


def test_waiting_events(owner, ask):
    with psycopg.connect(owner) as connection:
        connection.execute(
            """INSERT INTO outbox_messages VALUES
               (gen_random_uuid(), 'refund', '{}', now() - interval '5 minutes', NULL),
               (gen_random_uuid(), 'refund', '{}', now(), now())"""
        )
    [events] = ask(lambda database: database.waiting_events())
    assert (events["type"], events["waiting"]) == ("refund", 1)
    assert events["oldest_seconds"] >= 300


def test_the_holder_of_a_lock_is_found_without_values_from_its_statement(owner, ask):
    holder = psycopg.connect(owner, application_name="nightly-report")
    waiting = psycopg.connect(owner)
    with holder, waiting:
        holder.execute("LOCK TABLE products; SELECT 'ada@example.com'")
        with pytest.raises(psycopg.errors.QueryCanceled):
            waiting.execute("SET statement_timeout = '3s'")

            async def look(database):
                blocked = asyncio.to_thread(waiting.execute, "SELECT count(*) FROM products")
                query = asyncio.create_task(blocked)
                await asyncio.sleep(1)
                look.found = await database.blockers()
                look.transactions = await database.transactions()
                await query

            ask(look)
        waiting.rollback()
    [lock] = look.found
    assert lock["holder_application"] == "nightly-report"
    assert lock["holder_state"] == "idle in transaction"
    assert "ada@example.com" not in str(look.found) + str(look.transactions)
    assert "nightly-report" in [transaction["application"] for transaction in look.transactions]


def test_connections_and_tables(ask):
    assert ask(lambda database: database.connections())[0]["max_connections"] == 100
    assert "orders" in [table["table_name"] for table in ask(lambda database: database.tables())]


@pytest.mark.parametrize("sql", ["SELECT * FROM users", "SELECT * FROM orders", "CREATE TABLE x (id int)"])
def test_the_user_can_do_nothing_else(ask, sql):
    with pytest.raises((psycopg.errors.InsufficientPrivilege, psycopg.errors.ReadOnlySqlTransaction)):
        ask(lambda database: database.query(sql))


def test_a_database_that_is_down():
    async def run():
        async with create_pool("postgresql://ams_mcp@127.0.0.1:9/x") as pool:
            pool.timeout = 0.2
            await PostgresShopDatabase(pool).tables()

    with pytest.raises(ToolError, match="does not answer"):
        asyncio.run(run())
