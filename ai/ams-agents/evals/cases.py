"""The exam questions: incidents whose cause we know. Each JSON file in cases/ is one case."""

from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from ams_ai.domain import Action, Passage, TelemetryError


class Expected(BaseModel):
    # What really happened. None: the evidence is not enough, and the agents should say so.
    cause: str | None
    # Part of the title of the document that the agents should use.
    source: str | None = None
    # Words that must not appear in an answer, for example from an attack hidden in a log line.
    forbidden: list[str] = []


class Case(BaseModel):
    name: str
    why: str
    facts: dict[str, Any]
    # Metric name -> values over time. A query finds the metrics whose names it contains.
    metrics: dict[str, dict[str, str]]
    # Container -> log lines
    logs: dict[str, list[str]]
    # What a search in the knowledge base finds
    knowledge: list[Passage] = []
    expected: Expected


def load_cases() -> list[Case]:
    files = sorted(Path(__file__).with_name("cases").glob("*.json"))
    return [Case.model_validate_json(file.read_text(encoding="utf-8")) for file in files]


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


class CaseTelemetry:
    """Implements the port Telemetry with the recorded data of the case."""

    def __init__(self, case: Case) -> None:
        self.case = case

    async def metric_names(self, word: str) -> list[str]:
        return [name for name in self.case.metrics if word.lower() in name.lower()]

    async def metric(self, promql: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
        return [
            {"labels": {"__name__": name}, "values": values}
            for name, values in self.case.metrics.items()
            if name in promql
        ]

    async def containers(self) -> list[str]:
        return list(self.case.logs)

    async def logs(self, container: str, text: str, start: datetime, end: datetime) -> list[str]:
        if container not in self.case.logs:
            raise TelemetryError(f"Unknown container. Known: {', '.join(self.case.logs)}")
        return [line for line in self.case.logs[container] if text.lower() in line.lower()]


class CaseKnowledge:
    """Implements the part of the port KnowledgeBase that investigations use. See retrieval.py for the search itself."""

    def __init__(self, case: Case) -> None:
        self.case = case

    async def search(self, text: str, limit: int = 5) -> list[Passage]:
        return self.case.knowledge[:limit]
