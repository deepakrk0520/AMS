import json
import logging
import time
from typing import Any

from mcp.server import MCPServer, ServerRequestContext
from mcp.server.context import CallNext, HandlerResult
from prometheus_client import Counter, Histogram

from ams_mcp.ports import Logs, Metrics, ShopDatabase
from ams_mcp.tools.database import add_database_tools
from ams_mcp.tools.logs import add_log_tools
from ams_mcp.tools.monitoring import add_monitoring_tools
from ams_mcp.tools.shop import add_shop_tools

log = logging.getLogger(__name__)

CALLS = Counter("ams_mcp_tool_calls_total", "Calls of tools", ["tool", "outcome"])
DURATION = Histogram("ams_mcp_tool_seconds", "Time until a tool has answered", ["tool"])


def create_server(metrics: Metrics, logs: Logs, database: ShopDatabase) -> MCPServer:
    server = MCPServer(
        "shopsphere",
        version="0.1.0",
        instructions="Read-only tools for finding out what is wrong with the web shop ShopSphere. All times are UTC.",
        middleware=[record_calls],
    )
    add_shop_tools(server, database)
    add_database_tools(server, database)
    add_log_tools(server, logs)
    add_monitoring_tools(server, metrics)
    return server


async def record_calls(context: ServerRequestContext[Any], call_next: CallNext) -> HandlerResult:
    """Who asked what? One log line and metrics for each call of a tool."""
    if context.method != "tools/call":
        return await call_next(context)
    start = time.perf_counter()
    result = await call_next(context)
    seconds = time.perf_counter() - start
    tool, outcome = context.params["name"], "failed" if result.get("isError") else "answered"
    CALLS.labels(tool, outcome).inc()
    DURATION.labels(tool).observe(seconds)
    arguments = json.dumps(context.params.get("arguments"))
    log.info("Tool %s: %s", tool, outcome, extra={"tool": tool, "arguments": arguments, "seconds": round(seconds, 2)})
    return result
