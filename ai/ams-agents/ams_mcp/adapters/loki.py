import re
from datetime import datetime

import httpx2
from mcp.server.mcpserver.exceptions import ToolError

from ams_mcp.adapters.web import clock, get_data

MAX_LINES = 30
MAX_LINE_LENGTH = 500
MAX_POINTS = 20
# The logs of AMS itself are not for the agents: they would read what other agents have written.
HIDDEN = "ams-"


class Loki:
    """Adapter for the port Logs."""

    def __init__(self, http: httpx2.AsyncClient, url: str) -> None:
        self.http = http
        self.url = f"{url}/loki/api/v1"

    async def containers(self) -> list[str]:
        names = await get_data(self.http, f"{self.url}/label/service/values")
        return [name for name in names if not name.startswith(HIDDEN)]

    async def search(self, container: str, text: str, start: datetime, end: datetime) -> list[str]:
        data = await get_data(
            self.http,
            f"{self.url}/query_range",
            query=select(container, text),
            start=start.isoformat(),
            end=end.isoformat(),
            limit=MAX_LINES,
            direction="backward",
        )
        lines = [(int(time), line) for stream in data["result"] for time, line in stream["values"]]
        return [f"{clock(time / 1e9)} {line[:MAX_LINE_LENGTH]}" for time, line in sorted(lines)]

    async def count(self, container: str, text: str, start: datetime, end: datetime) -> dict[str, str]:
        step = max(60, int((end - start).total_seconds() / MAX_POINTS))
        data = await get_data(
            self.http,
            f"{self.url}/query_range",
            query=f"sum(count_over_time({select(container, text)} [{step}s]))",
            start=start.isoformat(),
            end=end.isoformat(),
            step=step,
        )
        return {clock(time): count for series in data["result"] for time, count in series["values"]}


def select(container: str, text: str) -> str:
    if container.startswith(HIDDEN):
        raise ToolError("These logs are not available")
    return f"{{service={quote(container)}}} |~ {quote('(?i)' + re.escape(text))}"


def quote(text: str) -> str:
    """A LogQL string. Without this, a quotation mark in the text could change the query."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'
