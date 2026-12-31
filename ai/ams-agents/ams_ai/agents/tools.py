"""What the evidence agent can do. All tools only read. MCP servers will offer more of them in Phase 10."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from langchain.tools import ToolRuntime, tool
from langchain_core.tools import BaseTool

from ams_ai.domain import KnowledgeBase, Telemetry


@dataclass(frozen=True)
class Period:
    """What the tools need to know, but the model does not decide: the time span of the incident."""

    start: datetime
    end: datetime


def create_tools(telemetry: Telemetry, knowledge: KnowledgeBase) -> list[BaseTool]:
    # The model sees the names, the arguments and the docstrings. It does not see `runtime`.

    @tool
    async def find_metrics(word: str) -> list[str]:
        """Find names of Prometheus metrics that contain a word, for example "payment", "redis" or "http"."""
        return await telemetry.metric_names(word)

    @tool
    async def query_metric(promql: str, runtime: ToolRuntime[Period]) -> list[dict[str, Any]]:
        """Run a PromQL query and get its values over time, from 30 minutes before the incident until now.

        Look up the metric names with find_metrics first. Use rate(...[5m]) for counters.
        """
        period = runtime.context
        return await telemetry.metric(promql, period.start - timedelta(minutes=30), period.end)

    @tool
    async def list_containers() -> list[str]:
        """List the containers whose logs can be searched."""
        return await telemetry.containers()

    @tool
    async def search_logs(container: str, text: str, runtime: ToolRuntime[Period]) -> list[str]:
        """Get the latest log lines of a container that contain a text, from 10 minutes before the incident until now.

        Upper and lower case do not matter. An empty text finds every line.
        """
        period = runtime.context
        return await telemetry.logs(container, text, period.start - timedelta(minutes=10), period.end)

    @tool
    async def search_knowledge(question: str) -> list[dict[str, str]]:
        """Search runbooks and earlier incidents, for example "Who holds the database connections?"."""
        return [passage.model_dump() for passage in await knowledge.search(question, limit=3)]

    return [find_metrics, query_metric, list_containers, search_logs, search_knowledge]
