from datetime import datetime

from mcp.server import MCPServer

from ams_mcp.ports import Rows, ShopDatabase
from ams_mcp.tools import READ_ONLY


def add_shop_tools(server: MCPServer, database: ShopDatabase) -> None:
    @server.tool(annotations=READ_ONLY)
    async def shop_activity(start: datetime, end: datetime) -> dict[str, Rows]:
        """Count orders and payments by status, during the incident and in a period of the same length before it.

        Shows what customers notice: fewer orders, or more orders with the status PAYMENT_FAILED.
        """
        return {"orders": await database.orders(start, end), "payments": await database.payments(start, end)}

    @server.tool(annotations=READ_ONLY)
    async def waiting_events() -> Rows:
        """List events, such as cancelled orders, that the services of the shop could not yet send to RabbitMQ.

        Shows the situation right now."""
        return await database.waiting_events()
