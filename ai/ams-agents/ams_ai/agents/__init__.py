"""Three agents with one task each. They do not know each other; workflow.py connects them."""

from dataclasses import dataclass

from ams_ai.agents.agent import Agent, AgentFactory
from ams_ai.agents.tools import create_tools
from ams_ai.domain import Diagnosis, Evidence, KnowledgeBase, Plan, Telemetry


@dataclass(frozen=True)
class Agents:
    evidence: Agent[Evidence]
    diagnosis: Agent[Diagnosis]
    planning: Agent[Plan]


def create_agents(factory: AgentFactory, telemetry: Telemetry, knowledge: KnowledgeBase) -> Agents:
    return Agents(
        evidence=factory.create("collect_evidence_v2", Evidence, create_tools(telemetry, knowledge)),
        diagnosis=factory.create("diagnose_incident_v2", Diagnosis),
        planning=factory.create("plan_resolution_v2", Plan),
    )
