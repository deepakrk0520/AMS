"""What the language model has cost. The budget and the reports read from here."""

from contextvars import ContextVar

from ams_ai.domain import Usage

# The investigation that is asking. Every asyncio task has its own value.
INCIDENT: ContextVar[str] = ContextVar("incident", default="")


class MemoryLedger:
    """Implements the port Ledger for evaluations and tests. It forgets everything at the end."""

    def __init__(self) -> None:
        self.entries: list[tuple[str, str, Usage]] = []  # incident, agent, usage

    async def add(self, agent: str, model: str, usage: Usage) -> None:
        self.entries.append((INCIDENT.get(), agent, usage))

    async def spent_today(self) -> float:
        return sum(usage.cost_usd for _, _, usage in self.entries)
