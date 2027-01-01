"""What the specialists can do. All tools only read."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from langchain.tools import tool
from langchain_core.tools import BaseTool

from ams_ai.domain import KnowledgeBase, Specialist

# The tools of the MCP server that each specialist may use (Allowlist). Nobody has a tool outside of their own subject.
TOOLS_OF = {
    Specialist.LOGS: frozenset({"list_containers", "search_logs", "count_logs"}),
    Specialist.METRICS: frozenset({"system_status", "find_metrics", "query_metric"}),
    Specialist.DATABASE: frozenset(
        {
            "shop_activity",
            "waiting_events",
            "database_connections",
            "database_transactions",
            "database_blockers",
            "database_tables",
        }
    ),
}
MCP_TOOLS = frozenset().union(*TOOLS_OF.values())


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
