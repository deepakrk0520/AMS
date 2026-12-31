"""Protection around every call of the language model.

Each class wraps the next one and passes the request on or refuses it (Decorator / Chain of Responsibility).
LangChain calls this middleware. app.py decides on the order.
"""

import time
from collections.abc import Awaitable, Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain.agents.middleware.types import ToolCallRequest
from langchain_core.messages import AIMessage, ToolMessage

from ams_ai.domain import Ledger, ModelUnavailable, UnusableAnswer, Usage
from ams_ai.metrics import BUDGET, Meter

type Handler = Callable[[ModelRequest], Awaitable[ModelResponse]]
type UsageOf = Callable[[AIMessage], Usage]


class AnswerInTime(AgentMiddleware):
    """Offers no tools with the last question, so the agent has to answer with what it has."""

    def __init__(self, max_questions: int) -> None:
        super().__init__()
        self.max_questions = max_questions

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        asked = sum(isinstance(message, AIMessage) for message in request.messages)
        return await handler(request.override(tools=[]) if asked == self.max_questions - 1 else request)


class RefuseRepeats(AgentMiddleware):
    """Within one round the same question brings nothing new. Small models ask again and again."""

    async def awrap_tool_call(
        self, request: ToolCallRequest, handler: Callable[[ToolCallRequest], Awaitable[ToolMessage]]
    ) -> ToolMessage:
        call = request.tool_call
        for message in request.state["messages"]:
            for earlier in getattr(message, "tool_calls", []):
                if earlier["id"] == call["id"]:
                    return await handler(request)
                if (earlier["name"], earlier["args"]) == (call["name"], call["args"]):
                    text = "You have already asked this, and the answer is above. Ask something else, or answer now."
                    return ToolMessage(text, tool_call_id=call["id"], name=call["name"])
        return await handler(request)


class CircuitBreaker(AgentMiddleware):
    """Stops asking for a while when the model fails again and again.

    closed: every question goes through. After `max_failures` in a row it opens.
    open: every question fails at once, without a request. After `pause` seconds the next one may try:
    if it works, the breaker closes again, otherwise it stays open for another pause.
    """

    def __init__(self, max_failures: int = 3, pause: float = 60, clock: Callable[[], float] = time.monotonic) -> None:
        super().__init__()
        self.max_failures = max_failures
        self.pause = pause
        self.clock = clock
        self.failures = 0
        self.retry_at = 0.0

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        if self.failures >= self.max_failures and self.clock() < self.retry_at:
            raise ModelUnavailable("Circuit breaker is open")
        try:
            response = await handler(request)
        except ModelUnavailable:
            self.failures += 1
            self.retry_at = self.clock() + self.pause
            raise
        except UnusableAnswer:
            self.failures = 0  # a bad answer still means that the model can be reached
            raise
        self.failures = 0
        return response


class DailyBudget(AgentMiddleware):
    """Refuses questions once today's money is spent. The day changes at midnight UTC."""

    def __init__(self, limit_usd: float, ledger: Ledger) -> None:
        super().__init__()
        self.limit_usd = limit_usd
        self.ledger = ledger
        BUDGET.set(limit_usd)

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        if await self.ledger.spent_today() >= self.limit_usd:
            raise ModelUnavailable(f"The daily budget of ${self.limit_usd:.2f} is spent")
        return await handler(request)


class Metered(AgentMiddleware):
    """Measures every question, also the refused ones, and writes down what it has cost."""

    def __init__(self, agent: str, model: str, usage_of: UsageOf, ledger: Ledger) -> None:
        super().__init__()
        self.agent = agent
        self.model = model
        self.meter = Meter(agent, model)
        self.usage_of = usage_of
        self.ledger = ledger

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        start = time.perf_counter()
        try:
            response = await handler(request)
        except ModelUnavailable:
            self.meter.record("unavailable", start)
            raise
        except UnusableAnswer as error:
            self.meter.record("unusable", start, error.usage)
            await self.ledger.add(self.agent, self.model, error.usage)
            raise
        usage = self.usage_of(response.result[0])
        self.meter.record("answered", start, usage)
        await self.ledger.add(self.agent, self.model, usage)
        return response
