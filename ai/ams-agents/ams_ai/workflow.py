"""The investigation as a graph (LangGraph). The graph decides who works next, not a language model.

                  +-> logs -----+
load -> recall ---+-> metrics --+-> diagnose -> recall_solutions -> plan -> report
                  +-> database -+      |
                        ^              |
                        +-- not sure --+

The three specialists work at the same time. If the lead is not sure, only those with an open question work again.
"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from operator import add
from typing import Annotated, Any, TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from ams_ai.agents import Agents
from ams_ai.agents.tools import Period
from ams_ai.domain import Diagnosis, Finding, Incidents, KnowledgeBase, Passage, Plan, Specialist, UnusableAnswer
from ams_ai.guardrails.output import clean_result, limit_confidence

SURE_ENOUGH = 0.7
MAX_ROUNDS = 2
MAX_TIMELINE = 50


def add_new(known: list[Passage], found: list[Passage]) -> list[Passage]:
    """New passages go to the end, so the numbers of the others stay the same."""
    return known + [passage for passage in found if passage not in known]


class Investigation(TypedDict, total=False):
    """The shared state. Every step reads what it needs and returns what it adds."""

    incident_id: str
    facts: dict[str, Any]
    knowledge: Annotated[list[Passage], add_new]
    findings: Annotated[list[Finding], add]  # each specialist adds to the list
    rounds: Annotated[int, add]  # how often the lead has looked at the findings
    warnings: Annotated[list[str], add]  # of the guardrails
    diagnosis: Diagnosis
    plan: Plan
    result: dict[str, Any]


class Workflow:
    def __init__(self, incidents: Incidents, knowledge: KnowledgeBase, agents: Agents, author: str) -> None:
        self.incidents = incidents
        self.knowledge = knowledge
        self.agents = agents
        self.author = author

    def compile(self, memory: BaseCheckpointSaver) -> CompiledStateGraph:
        graph = StateGraph(Investigation)
        graph.add_node("load", self.load)
        graph.add_node("recall", self.recall)
        for specialist in Specialist:
            graph.add_node(specialist, self.collect(specialist))
        graph.add_node("diagnose", self.diagnose)
        graph.add_node("recall_solutions", self.recall_solutions)
        graph.add_node("plan", self.plan)
        graph.add_node("report", self.report)

        graph.add_edge(START, "load")
        graph.add_edge("load", "recall")
        for specialist in Specialist:
            graph.add_edge("recall", specialist)
            # One edge each, and not one for all three: in a second round maybe only one of them works.
            graph.add_edge(specialist, "diagnose")
        graph.add_conditional_edges("diagnose", next_after_diagnosis, [*Specialist, "recall_solutions"])
        graph.add_edge("recall_solutions", "plan")
        graph.add_edge("plan", "report")
        graph.add_edge("report", END)
        return graph.compile(checkpointer=memory, name="investigation")

    async def load(self, state: Investigation) -> Investigation:
        return {"facts": choose_facts(await self.incidents.context(state["incident_id"]))}

    async def recall(self, state: Investigation) -> Investigation:
        """What do we know about these symptoms?"""
        incident, alerts = state["facts"]["incident"], state["facts"]["alerts"]
        symptoms = [incident["title"], incident["description"], *[f"{a['name']}: {a['summary']}" for a in alerts]]
        return {"knowledge": await self.knowledge.search("\n".join(symptoms))}

    async def recall_solutions(self, state: Investigation) -> Investigation:
        """What do we know about this cause? It may have little in common with the symptoms."""
        return {"knowledge": await self.knowledge.search(state["diagnosis"].possible_causes[0].cause, limit=3)}

    def collect(self, specialist: Specialist) -> Callable[[Investigation], Awaitable[Investigation]]:
        """The step of one specialist."""

        async def step(state: Investigation) -> Investigation:
            task = knowns(state)
            if "diagnosis" in state:
                task["open_questions"] = state["diagnosis"].questions_for(specialist)
            start = datetime.fromisoformat(state["facts"]["incident"]["created_at"])
            try:
                reply = await self.agents.specialists[specialist].run(task, Period(start, datetime.now(UTC)))
            except UnusableAnswer:
                # The others may have found the cause. Whoever reads the analysis gets to know what is missing.
                return {"warnings": [f"The specialist for {specialist} gave no usable answer."]}
            return {"findings": reply.answer.findings, "warnings": reply.warnings}

        return step

    async def diagnose(self, state: Investigation) -> Investigation:
        """The lead puts the findings of the specialists together."""
        reply = await self.agents.lead.run(knowns(state))
        diagnosis, warnings = limit_confidence(reply.answer, len(state["findings"]))
        return {"diagnosis": diagnosis, "rounds": 1, "warnings": reply.warnings + warnings}

    async def plan(self, state: Investigation) -> Investigation:
        diagnosis = state["diagnosis"].model_dump()
        reply = await self.agents.planning.run(knowns(state) | {"diagnosis": diagnosis})
        return {"plan": reply.answer, "warnings": reply.warnings}

    async def report(self, state: Investigation) -> Investigation:
        """Everything goes to AMS in one request, so there is never an analysis without its actions."""
        diagnosis, plan, findings, knowledge = state["diagnosis"], state["plan"], state["findings"], state["knowledge"]
        analysis = {
            "model": self.author,
            "summary": diagnosis.summary,
            "evidence": [show(finding) for finding in choose(diagnosis.supporting_findings, findings)],
            "possible_causes": [cause.model_dump() for cause in diagnosis.possible_causes],
            "causal_chain": diagnosis.causal_chain,
            "next_steps": plan.next_steps,
            "sources": titles(choose(diagnosis.used_knowledge + plan.used_knowledge, knowledge)),
        }
        analysis, actions, warnings = clean_result(analysis, plan.actions)
        analysis["warnings"] = list(dict.fromkeys(state["warnings"] + warnings))  # each one once
        return {"result": await self.incidents.add_result(state["incident_id"], analysis, actions)}


def next_after_diagnosis(state: Investigation) -> list[str]:
    """Several names mean: all of them at the same time."""
    diagnosis = state["diagnosis"]
    asked = {question.specialist for question in diagnosis.open_questions}
    unsure = diagnosis.confidence < SURE_ENOUGH and asked
    return sorted(asked) if unsure and state["rounds"] < MAX_ROUNDS else ["recall_solutions"]


def knowns(state: Investigation) -> dict[str, Any]:
    """What every agent gets to see. The numbers let it point to a finding or a passage."""
    findings, knowledge = state.get("findings", []), state["knowledge"]
    return {
        "facts": state["facts"],
        "knowledge": {n: passage.model_dump(exclude={"document_id"}) for n, passage in enumerate(knowledge, start=1)},
        "findings": {n: show(finding) for n, finding in enumerate(findings, start=1)},
    }


def show(finding: Finding) -> str:
    return f"{finding.fact} (Source: {finding.source})"


def choose[T](numbers: list[int], items: list[T]) -> list[T]:
    """The model may name a number that does not exist."""
    return [items[number - 1] for number in numbers if 1 <= number <= len(items)]


def titles(passages: list[Passage]) -> list[str]:
    """Each title once, in the same order."""
    return list(dict.fromkeys(passage.title for passage in passages))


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
        "timeline": [pick(entry, "created_at", "action", "details") for entry in context["timeline"][-MAX_TIMELINE:]],
        "earlier_incidents": [
            pick(earlier, "title", "severity", "created_at", "resolved_at")
            | {"analyses": [pick(analysis, "summary", "possible_causes") for analysis in earlier["analyses"]]}
            for earlier in context["earlier_incidents"]
        ],
        "earlier_decisions": [
            pick(action, "title", "risk", "status", "comment") for action in context["earlier_decisions"]
        ],
        "root_cause_hints": context["root_cause_hints"],
        "runnable_actions": context["runnable_actions"],
    }


def pick(source: dict[str, Any], *fields: str) -> dict[str, Any]:
    return {field: source[field] for field in fields}
