"""Three agents with one task each. They do not know each other; workflow.py connects them."""

from dataclasses import dataclass
from typing import Any

from ams_ai.agents.agent import Agent, AgentFactory, Reply
from ams_ai.agents.tools import Period, Toolbox, create_knowledge_tool
from ams_ai.domain import Diagnosis, Evidence, KnowledgeBase, Plan


class EvidenceAgent:
    """Is created anew for each task, because its tools depend on the period and on what the MCP server offers."""

    def __init__(self, factory: AgentFactory, toolbox: Toolbox, knowledge: KnowledgeBase) -> None:
        self.factory = factory
        self.toolbox = toolbox
        self.search_knowledge = create_knowledge_tool(knowledge)

    async def run(self, data: dict[str, Any], period: Period) -> Reply[Evidence]:
        tools = [*await self.toolbox.tools(period), self.search_knowledge]
        return await self.factory.create("collect_evidence_v5", Evidence, tools).run(data)


@dataclass(frozen=True)
class Agents:
    evidence: EvidenceAgent
    diagnosis: Agent[Diagnosis]
    planning: Agent[Plan]


def create_agents(factory: AgentFactory, toolbox: Toolbox, knowledge: KnowledgeBase) -> Agents:
    return Agents(
        evidence=EvidenceAgent(factory, toolbox, knowledge),
        diagnosis=factory.create("diagnose_incident_v4", Diagnosis),
        planning=factory.create("plan_resolution_v4", Plan),
    )
