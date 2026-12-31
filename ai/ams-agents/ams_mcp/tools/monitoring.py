from datetime import datetime

from mcp.server import MCPServer

from ams_mcp.ports import Metrics, Rows
from ams_mcp.tools import READ_ONLY


def add_monitoring_tools(server: MCPServer, metrics: Metrics) -> None:
    @server.tool(annotations=READ_ONLY)
    async def system_status() -> dict[str, Rows]:
        """Show which systems are up (1) or down (0), and which alerts are firing, right now."""
        return {
            "systems": await metrics.now('{__name__=~"up|pg_up|redis_up"}'),
            "alerts": await metrics.now('ALERTS{alertstate="firing"}'),
        }

    @server.tool(annotations=READ_ONLY)
    async def find_metrics(word: str) -> list[str]:
        """Find names of Prometheus metrics that contain a word, for example "payment", "redis" or "http"."""
        return await metrics.names(word)

    @server.tool(annotations=READ_ONLY)
    async def query_metric(promql: str, start: datetime, end: datetime) -> Rows:
        """Run a PromQL query and get its values over time, from 30 minutes before the incident until now.

        Look up the metric names with find_metrics first. Use rate(...[5m]) for counters.
        """
        return await metrics.over_time(promql, start, end)
