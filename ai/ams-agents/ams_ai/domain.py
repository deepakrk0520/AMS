"""The core: the results of the agents, and what the core needs from the outside world.

Incidents and Telemetry are "ports"; the classes in adapters/ implement them. The port for the language
model is LangChain's own BaseChatModel.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Protocol

from pydantic import BaseModel, ConfigDict, Field

Text = Annotated[str, Field(min_length=1, max_length=2000)]


class AgentAnswer(BaseModel):
    """An agent receives the class as a JSON schema and has to answer in this form."""

    # OpenAI's strict mode wants "additionalProperties: false" for every object.
    model_config = ConfigDict(extra="forbid")


class Finding(AgentAnswer):
    fact: Text
    source: Text


class Evidence(AgentAnswer):
    """The answer of the evidence agent."""

    findings: list[Finding] = Field(max_length=15)


class PossibleCause(AgentAnswer):
    cause: Text
    confidence: float = Field(ge=0, le=1)


class Diagnosis(AgentAnswer):
    """The answer of the diagnosis agent. It points to findings by number, so it cannot invent new facts."""

    summary: Text
    possible_causes: list[PossibleCause] = Field(min_length=1, max_length=5)
    supporting_findings: list[int] = Field(max_length=15)
    open_questions: list[Text] = Field(max_length=5)

    @property
    def confidence(self) -> float:
        return max(cause.confidence for cause in self.possible_causes)


class Risk(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Action(AgentAnswer):
    """A change that a person has to approve in AMS."""

    title: str = Field(min_length=1, max_length=200)
    reason: Text
    risk: Risk


class Plan(AgentAnswer):
    """The answer of the planning agent."""

    next_steps: list[Text] = Field(min_length=1, max_length=10)
    actions: list[Action] = Field(max_length=3)


class Incidents(Protocol):
    """Port: where incidents come from and results go to."""

    async def waiting(self) -> list[dict[str, Any]]: ...

    async def context(self, incident_id: str) -> dict[str, Any]: ...

    async def add_result(self, incident_id: str, analysis: dict[str, Any], actions: list[Action]) -> dict[str, Any]: ...


class Telemetry(Protocol):
    """Port: measurements and logs of the running systems. Reading only."""

    async def metric_names(self, word: str) -> list[str]: ...

    async def metric(self, promql: str, start: datetime, end: datetime) -> list[dict[str, Any]]: ...

    async def containers(self) -> list[str]: ...

    async def logs(self, container: str, text: str, start: datetime, end: datetime) -> list[str]: ...


class TelemetryError(Exception):
    """The agent gets to read this message, so it can correct its question or go on without an answer."""


class Unavailable(Exception):
    """Temporary: the same investigation can go on later."""


class ModelUnavailable(Unavailable):
    pass


class AmsUnavailable(Unavailable):
    pass


class MemoryUnavailable(Unavailable):
    pass


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cost_usd: float


NOTHING_USED = Usage(0, 0, 0)


class UnusableAnswer(Exception):
    """The model answered, but not with something we can use. It has to be paid all the same."""

    def __init__(self, reason: str, usage: Usage = NOTHING_USED) -> None:
        super().__init__(reason)
        self.usage = usage


class IncidentNotFound(Exception):
    pass


class AlreadyRunning(Exception):
    pass
