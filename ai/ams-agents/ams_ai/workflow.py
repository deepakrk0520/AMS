"""The investigation as a graph (LangGraph). The graph decides who works next, not a language model.

load -> collect_evidence -> diagnose -> plan -> report
              ^                |
              +--- not sure ---+
"""

from datetime import UTC, datetime
from operator import add
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from ams_ai.agents import Agents
from ams_ai.agents.tools import Period
from ams_ai.domain import Diagnosis, Finding, Incidents, Plan

SURE_ENOUGH = 0.7
MAX_ROUNDS = 2


class Investigation(TypedDict, total=False):
    """The shared state. Every step reads what it needs and returns what it adds."""

    incident_id: str
    facts: dict[str, Any]
    findings: Annotated[list[Finding], add]  # each round adds to the list
    rounds: Annotated[int, add]
    diagnosis: Diagnosis
    plan: Plan
    result: dict[str, Any]


class Workflow:
    def __init__(self, incidents: Incidents, agents: Agents, author: str) -> None:
        self.incidents = incidents
        self.agents = agents
        self.author = author

    def compile(self, memory: BaseCheckpointSaver) -> CompiledStateGraph:
        graph = StateGraph(Investigation)
        graph.add_node("load", self.load)
        graph.add_node("collect_evidence", self.collect_evidence)
        graph.add_node("diagnose", self.diagnose)
        graph.add_node("plan", self.plan)
        graph.add_node("report", self.report)

        graph.add_edge(START, "load")
        graph.add_edge("load", "collect_evidence")
        graph.add_edge("collect_evidence", "diagnose")
        graph.add_conditional_edges("diagnose", next_after_diagnosis)
        graph.add_edge("plan", "report")
        graph.add_edge("report", END)
        return graph.compile(checkpointer=memory, name="investigation")

    async def load(self, state: Investigation) -> Investigation:
        return {"facts": choose_facts(await self.incidents.context(state["incident_id"]))}

    async def collect_evidence(self, state: Investigation) -> Investigation:
        task = {"facts": state["facts"], "findings": numbered(state)}
        if "diagnosis" in state:
            task["open_questions"] = state["diagnosis"].open_questions
        start = datetime.fromisoformat(state["facts"]["incident"]["created_at"])
        evidence = await self.agents.evidence.run(task, Period(start, datetime.now(UTC)))
        return {"findings": evidence.findings, "rounds": 1}

    async def diagnose(self, state: Investigation) -> Investigation:
        return {"diagnosis": await self.agents.diagnosis.run({"facts": state["facts"], "findings": numbered(state)})}

    async def plan(self, state: Investigation) -> Investigation:
        task = {"facts": state["facts"], "findings": numbered(state), "diagnosis": state["diagnosis"].model_dump()}
        return {"plan": await self.agents.planning.run(task)}

    async def report(self, state: Investigation) -> Investigation:
        """Everything goes to AMS in one request, so there is never an analysis without its actions."""
        diagnosis, plan, findings = state["diagnosis"], state["plan"], numbered(state)
        analysis = {
            "model": self.author,
            "summary": diagnosis.summary,
            # The model may name a number that does not exist.
            "evidence": [findings[number] for number in diagnosis.supporting_findings if number in findings],
            "possible_causes": [cause.model_dump() for cause in diagnosis.possible_causes],
            "next_steps": plan.next_steps,
        }
        return {"result": await self.incidents.add_result(state["incident_id"], analysis, plan.actions)}


def next_after_diagnosis(state: Investigation) -> Literal["collect_evidence", "plan"]:
    diagnosis = state["diagnosis"]
    unsure = diagnosis.confidence < SURE_ENOUGH and diagnosis.open_questions
    return "collect_evidence" if unsure and state["rounds"] < MAX_ROUNDS else "plan"


def numbered(state: Investigation) -> dict[int, str]:
    return {
        number: f"{finding.fact} (Source: {finding.source})"
        for number, finding in enumerate(state.get("findings", []), start=1)
    }


def choose_facts(context: dict[str, Any]) -> dict[str, Any]:
    """Chooses what the agents get to see. Names and email addresses of the AMS users are left out."""
    incident = context["incident"]
    return {
        "service": pick(context["service"], "name", "description", "status", "last_checked_at"),
        "incident": pick(incident, "title", "description", "severity", "status", "created_at"),
        "alerts": [
            pick(alert, "name", "summary", "severity", "status", "labels", "starts_at", "ends_at")
            for alert in incident["alerts"]
        ],
        "health_checks": context["health_checks"],
        "timeline": [pick(entry, "created_at", "action", "details") for entry in context["timeline"]],
        "earlier_incidents": [
            pick(earlier, "title", "severity", "created_at", "resolved_at")
            | {"analyses": [pick(analysis, "summary", "possible_causes") for analysis in earlier["analyses"]]}
            for earlier in context["earlier_incidents"]
        ],
        "earlier_decisions": [
            pick(action, "title", "risk", "status", "comment") for action in context["earlier_decisions"]
        ],
    }


def pick(source: dict[str, Any], *fields: str) -> dict[str, Any]:
    return {field: source[field] for field in fields}
