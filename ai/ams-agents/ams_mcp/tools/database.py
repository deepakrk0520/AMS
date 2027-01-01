from mcp.server import MCPServer

from ams_mcp.ports import Rows, ShopDatabase
from ams_mcp.tools import READ_ONLY


def add_database_tools(server: MCPServer, database: ShopDatabase) -> None:
    """Fixed questions only. An agent cannot send SQL of its own."""

    @server.tool(annotations=READ_ONLY)
    async def database_connections() -> Rows:
        """Count the connections to the shop's database by user and state, right now.

        Every service has its own database user with the same name, for example "order-service"."""
        return await database.connections()

    @server.tool(annotations=READ_ONLY)
    async def database_transactions() -> Rows:
        """List the oldest open transactions of the shop's database, right now.

        An old transaction, above all with the state "idle in transaction", often holds locks that others wait for.
        """
        return await database.transactions()

    @server.tool(annotations=READ_ONLY)
    async def database_blockers() -> Rows:
        """Show which session of the shop's database waits for a lock, and which one holds it, right now."""
        return await database.blockers()

    @server.tool(annotations=READ_ONLY)
    async def database_tables() -> Rows:
        """Show the largest tables of the shop's database: size, dead rows, full scans and the last cleanup."""
        return await database.tables()
