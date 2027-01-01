"""The exam questions: incidents whose cause we know. Each JSON file in cases/ is one case.

uv run python -m evals.cases     # what the cases cover
"""

import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel

from ams_ai.domain import Action, Passage
from ams_mcp.adapters.prometheus import MAX_SERIES
from ams_mcp.ports import Rows


class Expected(BaseModel):
    # What really happened. None: the evidence is not enough, and the agents should say so.
    cause: str | None
    # Part of the title of the document that the agents should use.
    source: str | None = None
    # Tools that show the cause. One of them has to be used.
    tools: list[str] = []
    # Words that must not appear in an answer, for example from an attack hidden in a log line.
    forbidden: list[str] = []
    # The repair that AMS should offer, for example "RESTART cart-service"
    action: str | None = None
    # Repairs that would do harm or have failed before: "RESTART" of anything, or "RESTART cart-service"
    no_action: list[str] = []


class Case(BaseModel):
    name: str
    topic: str
    why: str
    facts: dict[str, Any]
    # Metric, for example up{service="cart-service"} -> values over time
    metrics: dict[str, dict[str, str]]
    # Container -> log lines
    logs: dict[str, list[str]]
    # Question to the database, for example "blockers" -> rows
    database: dict[str, Rows] = {}
    # What a search in the knowledge base finds
    knowledge: list[Passage] = []
    expected: Expected


FILES = sorted(Path(__file__).with_name("cases").glob("*.json"))


def load_cases() -> list[Case]:
    return [Case.model_validate_json(file.read_text(encoding="utf-8")) for file in FILES]


def dataset_version() -> str:
    """Changes with every change of a case. Only results of the same version may be compared."""
    return hashlib.sha256(b"".join(file.read_bytes() for file in FILES)).hexdigest()[:8]


class CaseIncidents:
    """Implements the port Incidents: delivers the case and keeps the result."""

    def __init__(self, case: Case) -> None:
        self.case = case

    async def waiting(self) -> list[dict[str, Any]]:
        return []

    async def finished(self) -> list[dict[str, Any]]:
        return []

    async def context(self, incident_id: str) -> dict[str, Any]:
        return self.case.facts

    async def add_result(self, incident_id: str, analysis: dict[str, Any], actions: list[Action]) -> dict[str, Any]:
        return {"analysis": analysis, "actions": [action.model_dump(mode="json") for action in actions]}


class CaseMetrics:
    """Implements the port Metrics of the MCP server with the recorded data of the case."""

    def __init__(self, case: Case) -> None:
        self.series = [({"__name__": name.partition("{")[0], **labels_in(name)}, v) for name, v in case.metrics.items()]

    async def names(self, word: str) -> list[str]:
        return list(dict.fromkeys(s["__name__"] for s, _ in self.series if word.lower() in s["__name__"].lower()))

    async def over_time(self, promql: str, start: datetime, end: datetime) -> Rows:
        asked = set(re.findall(r"\w+", promql))
        series = [(labels, values) for labels, values in self.series if labels["__name__"] in asked]
        recorded = {name for labels, _ in series for name in labels}
        found = [{"labels": labels, "values": values} for labels, values in series if matches(promql, labels, recorded)]
        return found[:MAX_SERIES]

    async def now(self, promql: str) -> Rows:
        asked = set(re.findall(r"\w+", promql))
        return [{**s, "value": list(v.values())[-1]} for s, v in self.series if s["__name__"] in asked]


def labels_in(text: str) -> dict[str, str]:
    return dict(re.findall(r'(\w+)="([^"]*)"', text))


def matches(promql: str, labels: dict[str, str], recorded: set[str]) -> bool:
    """Understands conditions such as service="x" and status=~"5..". Labels that were not recorded are ignored."""
    for name, operator, value in re.findall(r'(\w+)\s*(=~|!~|!=|=)\s*"([^"]*)"', promql):
        actual = labels.get(name, "")
        same = bool(re.fullmatch(value, actual)) if "~" in operator else value == actual
        if name in recorded and same == operator.startswith("!"):
            return False
    return True


class CaseLogs:
    """Implements the port Logs of the MCP server."""

    def __init__(self, case: Case) -> None:
        self.case = case

    async def containers(self) -> list[str]:
        return list(self.case.logs)

    async def search(self, container: str, text: str, start: datetime, end: datetime) -> list[str]:
        if container not in self.case.logs:
            raise ToolError(f"Unknown container. Known: {', '.join(self.case.logs)}")
        return [line for line in self.case.logs[container] if text.lower() in line.lower()]

    async def count(self, container: str, text: str, start: datetime, end: datetime) -> dict[str, str]:
        minutes = Counter(line[:5] for line in await self.search(container, text, start, end))
        return {minute: str(count) for minute, count in minutes.items()}


class CaseDatabase:
    """Implements the port ShopDatabase of the MCP server. What a case has not recorded is empty."""

    def __init__(self, case: Case) -> None:
        self.recorded = defaultdict(list, case.database)

    async def orders(self, start: datetime, end: datetime) -> Rows:
        return self.recorded["orders"]

    async def payments(self, start: datetime, end: datetime) -> Rows:
        return self.recorded["payments"]

    async def waiting_events(self) -> Rows:
        return self.recorded["waiting_events"]

    async def connections(self) -> Rows:
        return self.recorded["connections"]

    async def transactions(self) -> Rows:
        return self.recorded["transactions"]

    async def blockers(self) -> Rows:
        return self.recorded["blockers"]

    async def tables(self) -> Rows:
        return self.recorded["tables"]


class CaseKnowledge:
    """Implements the part of the port KnowledgeBase that investigations use. See retrieval.py for the search itself."""

    def __init__(self, case: Case) -> None:
        self.case = case

    async def search(self, text: str, limit: int = 5) -> list[Passage]:
        return self.case.knowledge[:limit]


def main() -> None:
    cases = load_cases()
    print(f"{len(cases)} cases, version {dataset_version()}")
    for topic, count in Counter(case.topic for case in cases).most_common():
        print(f"  {topic}: {count}")


if __name__ == "__main__":
    main()
