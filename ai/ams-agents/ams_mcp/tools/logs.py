from datetime import datetime
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

from ams_mcp.ports import Logs
from ams_mcp.tools import READ_ONLY

Search = Annotated[str, Field(max_length=200)]


def add_log_tools(server: MCPServer, logs: Logs) -> None:
    @server.tool(annotations=READ_ONLY)
    async def list_containers() -> list[str]:
        """List the containers whose logs can be searched."""
        return await logs.containers()

    @server.tool(annotations=READ_ONLY)
    async def search_logs(container: str, text: Search, start: datetime, end: datetime) -> list[str]:
        """Get the latest log lines of a container that contain a text, from 30 minutes before the incident until now.

        Upper and lower case do not matter. An empty text finds every line.
        """
        return await logs.search(container, text, start, end)

    @server.tool(annotations=READ_ONLY)
    async def count_logs(container: str, text: Search, start: datetime, end: datetime) -> dict[str, str]:
        """Count the log lines of a container that contain a text, over time. Shows when a problem began or ended."""
        return await logs.count(container, text, start, end)
