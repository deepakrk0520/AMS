from datetime import UTC, datetime
from typing import Any

import httpx2
from mcp.server.mcpserver.exceptions import ToolError


async def get_data(http: httpx2.AsyncClient, url: str, **params: Any) -> Any:
    """Prometheus and Loki answer in the same form. The model gets to read the text of a ToolError."""
    try:
        response = await http.get(url, params=params)
    except httpx2.HTTPError as error:
        raise ToolError("This system cannot be reached at the moment. Go on without it.") from error
    if response.is_client_error:
        raise ToolError(f"The query is wrong: {response.text[:300]}")
    if response.is_error:
        raise ToolError("This system has a problem at the moment. Go on without it.")
    return response.json()["data"]


def clock(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, UTC).strftime("%H:%M:%S")
