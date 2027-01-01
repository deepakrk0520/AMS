"""The core: the results of the agents, and what the core needs from the outside world.

Incidents and Telemetry are "ports"; the classes in adapters/ implement them. The port for the language
model is LangChain's own BaseChatModel.
"""

from collections.abc import Collection
from dataclasses import dataclass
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


class Specialist(StrEnum):
    """Who collects evidence. Each one knows one kind of source and has only the tools for it."""

    LOGS = "logs"
    METRICS = "metrics"
    DATABASE = "database"


class Evidence(AgentAnswer):
    """The answer of a specialist."""

    findings: list[Finding] = Field(max_length=15)


class PossibleCause(AgentAnswer):
    cause: Text
    confidence: float = Field(ge=0, le=1)


class OpenQuestion(AgentAnswer):
    specialist: Specialist
    question: Text


class Diagnosis(AgentAnswer):
    """The answer of the lead agent. It points to findings and passages by number, so it
    cannot invent new ones."""

    summary: Text
    possible_causes: list[PossibleCause] = Field(min_length=1, max_length=5)
    supporting_findings: list[int] = Field(max_length=15)
    used_knowledge: list[int] = Field(max_length=10)
    causal_chain: list[Text] = Field(max_length=6)
    open_questions: list[OpenQuestion] = Field(max_length=5)

    @property
    def confidence(self) -> float:
        return max(cause.confidence for cause in self.possible_causes)

    def questions_for(self, specialist: Specialist) -> list[str]:
        return [one.question for one in self.open_questions if one.specialist == specialist]


class Risk(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ActionKind(StrEnum):
    RESTART = "RESTART"
    SCALE = "SCALE"
    ROLLBACK = "ROLLBACK"
    CONFIGURATION = "CONFIGURATION"
    DATA = "DATA"
    OTHER = "OTHER"


class Action(AgentAnswer):
    """A change that a person has to approve in AMS. The rules of AMS decide who, and may refuse it."""

    kind: ActionKind
    # The service to be changed, by its name in AMS. AMS runs the action only if it knows how.
    target: str | None = Field(max_length=100)
    title: str = Field(min_length=1, max_length=200)
    reason: Text
    risk: Risk


class Plan(AgentAnswer):
    """The answer of the planning agent."""

    next_steps: list[Text] = Field(min_length=1, max_length=10)
    actions: list[Action] = Field(max_length=3)
    used_knowledge: list[int] = Field(max_length=10)


class Document(BaseModel):
    """Something worth knowing, for example a runbook. The text is Markdown."""

    id: str
    kind: str
    title: str
    text: str


class Passage(BaseModel):
    """A part of a document, small enough to be found and read on its own."""

    document_id: str
    title: str
    section: str
    text: str


class Incidents(Protocol):
    """Port: where incidents come from and results go to."""

    async def waiting(self) -> list[dict[str, Any]]: ...

    async def context(self, incident_id: str) -> dict[str, Any]: ...

    async def finished(self) -> list[dict[str, Any]]: ...

    async def add_result(self, incident_id: str, analysis: dict[str, Any], actions: list[Action]) -> dict[str, Any]: ...


class Embeddings(Protocol):
    """Port: turns texts into vectors. Texts with a similar meaning get similar vectors."""

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class Reranker(Protocol):
    """Port: says how well each text answers the question. Only the order of the numbers has a meaning."""

    async def score(self, question: str, texts: list[str]) -> list[float]: ...


class KnowledgeBase(Protocol):
    """Port: finds passages, and is kept up to date by knowledge/ingestion.py."""

    async def search(self, text: str, limit: int = 5) -> list[Passage]: ...

    async def fingerprints(self, kind: str) -> dict[str, str]: ...

    async def save(self, document: Document, fingerprint: str, passages: list[Passage]) -> None: ...

    async def remove(self, document_ids: Collection[str]) -> None: ...


class ToolProblem(Exception):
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


class Ledger(Protocol):
    """Port: remembers what the language model has cost."""

    async def add(self, agent: str, model: str, usage: Usage) -> None: ...

    async def spent_today(self) -> float: ...


class ToolsUnavailable(Unavailable):
    """The MCP server does not answer."""


class UnusableAnswer(Exception):
    """The model answered, but not with something we can use. It has to be paid all the same."""

    def __init__(self, reason: str, usage: Usage = NOTHING_USED) -> None:
        super().__init__(reason)
        self.usage = usage


class IncidentNotFound(Exception):
    pass


class AlreadyRunning(Exception):
    pass
