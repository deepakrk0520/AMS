"""The core: what an analysis is, and what the core needs from the outside world.

Nothing here knows OpenAI, HTTP or FastAPI. LanguageModel and Incidents are "ports"; the classes in
adapters/ implement them.
"""

from dataclasses import dataclass
from typing import Annotated, Any, Protocol

from pydantic import BaseModel, Field

from ams_ai.prompts import Prompt

Text = Annotated[str, Field(min_length=1, max_length=2000)]


class PossibleCause(BaseModel):
    cause: Text
    confidence: float = Field(ge=0, le=1)


class Analysis(BaseModel):
    """The model receives this as a JSON schema and has to answer in this form."""

    summary: Text
    evidence: list[Text] = Field(max_length=10)
    possible_causes: list[PossibleCause] = Field(min_length=1, max_length=5)
    next_steps: list[Text] = Field(min_length=1, max_length=10)


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cost_usd: float


@dataclass(frozen=True)
class Answer[T]:
    content: T
    usage: Usage


class LanguageModel(Protocol):
    """Port: something that answers a prompt with an object of the wanted type."""

    name: str

    async def ask[T: BaseModel](self, prompt: Prompt, data: str, answer_type: type[T]) -> Answer[T]: ...


class Incidents(Protocol):
    """Port: where incidents come from and analyses go to."""

    async def waiting(self) -> list[dict[str, Any]]: ...

    async def context(self, incident_id: str) -> dict[str, Any]: ...

    async def add_analysis(self, incident_id: str, author: str, analysis: Analysis) -> dict[str, Any]: ...


class ModelUnavailable(Exception):
    """Temporary: the same question may work later."""


class UnusableAnswer(Exception):
    """The model answered, but not with something we can use. It has to be paid all the same."""

    def __init__(self, reason: str, usage: Usage | None = None) -> None:
        super().__init__(reason)
        self.usage = usage


class IncidentNotFound(Exception):
    pass


class AmsUnavailable(Exception):
    pass
