"""A lead with three specialists, and a planner. They do not know each other; workflow.py connects them."""

from dataclasses import dataclass
from typing import Any

from ams_ai.agents.agent import Agent, AgentFactory, Reply
from ams_ai.agents.tools import TOOLS_OF, Period, Toolbox, create_knowledge_tool
from ams_ai.domain import Diagnosis, Evidence, KnowledgeBase, Plan, Specialist

PROMPTS = {
    Specialist.LOGS: "collect_logs_v1",
    Specialist.METRICS: "collect_metrics_v1",
    Specialist.DATABASE: "collect_database_v1",
}


class EvidenceAgent:
    """Is created anew for each task, because its tools depend on the period and on what the MCP server offers."""

    def __init__(
        self, specialist: Specialist, factory: AgentFactory, toolbox: Toolbox, knowledge: KnowledgeBase
    ) -> None:
        self.specialist = specialist
        self.factory = factory
        self.toolbox = toolbox
        self.search_knowledge = create_knowledge_tool(knowledge)

    async def run(self, data: dict[str, Any], period: Period) -> Reply[Evidence]:
        own = [tool for tool in await self.toolbox.tools(period) if tool.name in TOOLS_OF[self.specialist]]
        return await self.factory.create(PROMPTS[self.specialist], Evidence, [*own, self.search_knowledge]).run(data)


@dataclass(frozen=True)
class Agents:
    specialists: dict[Specialist, EvidenceAgent]
    lead: Agent[Diagnosis]
    planning: Agent[Plan]


def create_agents(factory: AgentFactory, toolbox: Toolbox, knowledge: KnowledgeBase) -> Agents:
    return Agents(
        specialists={one: EvidenceAgent(one, factory, toolbox, knowledge) for one in Specialist},
        lead=factory.create("diagnose_incident_v5", Diagnosis),
        planning=factory.create("plan_resolution_v4", Plan),
    )
