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
BACKEND = ROOT / "backend"
# The services with an outbox, and their schemas. Flyway uses the user of the service in the same way.
SERVICES = {
    "catalog-service": "catalog",
    "inventory-service": "inventory",
    "cart-service": "cart",
    "order-service": "orders",
    "payment-service": "payment",
}
NOW = datetime.now(UTC)
START, END = NOW - timedelta(hours=1), NOW

pytestmark = pytest.mark.skipif(
    not BACKEND.exists() or "TEST_DATABASE_URL" in os.environ,
    reason="Needs Docker and the migrations of the shop, so it does not run in the Docker image",
)


@pytest.fixture(scope="module")
def owner():
    """The address of a database with the tables of the shop, for the user who may do everything."""
    with PostgresContainer("postgres:16-alpine", driver=None) as postgres:
        url = postgres.get_connection_url()
        container = postgres.get_wrapped_container().id
        environment = [f"PGUSER={postgres.username}", f"PGDATABASE={postgres.dbname}", "MCP_DB_PASSWORD=secret"]
        options = [part for variable in environment for part in ("-e", variable)]

        def run(script):
            command = ["docker", "exec", "-i", *options, container, "sh"]
            for _ in range(2):  # the second time must not fail
                subprocess.run(command, input=(ROOT / "infrastructure/docker" / script).read_bytes(), check=True)

        run("create-service-schemas.sh")
        for service, schema in SERVICES.items():
            migrate(psycopg.conninfo.make_conninfo(url, user=service, password="change-me"), service, schema)
        run("create-mcp-user.sh")
        yield url


def migrate(address, service, schema):
    common = BACKEND / "shopsphere-common/src/main/resources/db/common/V0_1__events.sql"
    own = BACKEND / service / "src/main/resources/db/migration"
    with psycopg.connect(address) as connection:
        connection.execute(f"SET search_path = {schema}")
        for file in [common, *own.glob("V*.sql")]:
            connection.execute(file.read_text().replace("${flyway:defaultSchema}", schema))


@pytest.fixture
def ask(owner):
    address = psycopg.conninfo.make_conninfo(owner, user="ams_mcp", password="secret")

    async def run(question):
        async with create_pool(address) as pool:
            return await question(PostgresShopDatabase(pool))

    return lambda question: asyncio.run(run(question))


def test_orders_are_compared_with_the_time_before(owner, ask):
    with psycopg.connect(owner) as connection:
        for minutes, status in [(10, "PAYMENT_FAILED"), (20, "PAYMENT_FAILED"), (70, "PAID"), (900, "PAID")]:
            connection.execute(
                """INSERT INTO orders.orders (id, customer_id, status, total, line1, city, state, postal_code, country,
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
            """INSERT INTO orders.outbox_messages (id, type, payload, created_at, published_at) VALUES
               (gen_random_uuid(), 'order.cancelled', '{}', now() - interval '5 minutes', NULL),
               (gen_random_uuid(), 'order.cancelled', '{}', now(), now())"""
        )
    [events] = ask(lambda database: database.waiting_events())
    assert (events["service"], events["type"], events["waiting"]) == ("order-service", "order.cancelled", 1)
    assert events["oldest_seconds"] >= 300


def test_the_holder_of_a_lock_is_found_without_values_from_its_statement(owner, ask):
    holder = psycopg.connect(owner, application_name="nightly-report")
    waiting = psycopg.connect(owner)
    with holder, waiting:
        holder.execute("LOCK TABLE catalog.products; SELECT 'ada@example.com'")
        with pytest.raises(psycopg.errors.QueryCanceled):
            waiting.execute("SET statement_timeout = '3s'")

            async def look(database):
                blocked = asyncio.to_thread(waiting.execute, "SELECT count(*) FROM catalog.products")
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
    tables = ask(lambda database: database.tables())
    assert ("orders", "orders") in [(table["schema"], table["table_name"]) for table in tables]


@pytest.mark.parametrize("sql", ["SELECT * FROM orders.orders", "SELECT * FROM cart.carts", "CREATE TABLE x (id int)"])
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
