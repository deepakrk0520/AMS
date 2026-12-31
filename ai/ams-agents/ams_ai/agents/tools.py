"""What the evidence agent can do. All tools only read."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from langchain.tools import tool
from langchain_core.tools import BaseTool

from ams_ai.domain import KnowledgeBase

# Tools of the MCP server that the agent may use (Allowlist).
MCP_TOOLS = frozenset(
    {
        "shop_activity",
        "waiting_events",
        "database_connections",
        "database_transactions",
        "database_blockers",
        "database_tables",
        "list_containers",
        "search_logs",
        "count_logs",
        "system_status",
        "find_metrics",
        "query_metric",
    }
)


@dataclass(frozen=True)
class Period:
    """The time span of the incident."""

    start: datetime
    end: datetime


class Toolbox(Protocol):
    """Port: tools for looking at the shop during a period."""

    async def tools(self, period: Period) -> list[BaseTool]: ...


def create_knowledge_tool(knowledge: KnowledgeBase) -> BaseTool:
    # The model sees the name, the argument and the docstring.
    @tool
    async def search_knowledge(question: str) -> list[dict[str, str]]:
        """Search runbooks and earlier incidents, for example "Who holds the database connections?"."""
        return [passage.model_dump() for passage in await knowledge.search(question, limit=3)]

    return search_knowledge
