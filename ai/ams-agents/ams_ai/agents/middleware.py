"""Protection around every call of the language model.

Each class wraps the next one and passes the request on or refuses it (Decorator / Chain of Responsibility).
LangChain calls this middleware. app.py decides on the order.
"""

import logging
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse
from langchain_core.messages import AIMessage
from prometheus_client import Counter, Histogram

from ams_ai.domain import NOTHING_USED, ModelUnavailable, UnusableAnswer, Usage

log = logging.getLogger(__name__)

type Handler = Callable[[ModelRequest], Awaitable[ModelResponse]]
type UsageOf = Callable[[AIMessage], Usage]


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

    def __init__(
        self, limit_usd: float, usage_of: UsageOf, today: Callable[[], date] = lambda: datetime.now(UTC).date()
    ) -> None:
        super().__init__()
        self.limit_usd = limit_usd
        self.usage_of = usage_of
        self.today = today
        self.day = today()
        self.spent_usd = 0.0

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        if self.day != self.today():
            self.day = self.today()
            self.spent_usd = 0.0
        if self.spent_usd >= self.limit_usd:
            raise ModelUnavailable(f"The daily budget of ${self.limit_usd:.2f} is spent")
        try:
            response = await handler(request)
        except UnusableAnswer as error:
            self.spent_usd += error.usage.cost_usd
            raise
        self.spent_usd += self.usage_of(response.result[0]).cost_usd
        return response


QUESTIONS = Counter("ams_ai_questions_total", "Questions to the language model", ["agent", "model", "outcome"])
TOKENS = Counter("ams_ai_tokens_total", "Tokens used", ["agent", "model", "direction"])
COST = Counter("ams_ai_cost_usd_total", "Cost in US dollars, at most", ["agent", "model"])
DURATION = Histogram(
    "ams_ai_question_seconds", "Time until the answer", ["agent", "model"], buckets=[1, 2, 5, 10, 20, 40, 60, 120, 240]
)


class Metered(AgentMiddleware):
    """Writes a log line and Prometheus metrics for every question."""

    def __init__(self, agent: str, model: str, usage_of: UsageOf) -> None:
        super().__init__()
        self.labels = {"agent": agent, "model": model}
        self.usage_of = usage_of

    async def awrap_model_call(self, request: ModelRequest, handler: Handler) -> ModelResponse:
        start = time.perf_counter()
        try:
            response = await handler(request)
        except ModelUnavailable:
            self.record("unavailable", start, NOTHING_USED)
            raise
        except UnusableAnswer as error:
            self.record("unusable", start, error.usage)
            raise
        self.record("answered", start, self.usage_of(response.result[0]))
        return response

    def record(self, outcome: str, start: float, usage: Usage) -> None:
        seconds = time.perf_counter() - start
        QUESTIONS.labels(**self.labels, outcome=outcome).inc()
        TOKENS.labels(**self.labels, direction="input").inc(usage.input_tokens)
        TOKENS.labels(**self.labels, direction="output").inc(usage.output_tokens)
        COST.labels(**self.labels).inc(usage.cost_usd)
        DURATION.labels(**self.labels).observe(seconds)
        log.info(
            "Language model: %s",
            outcome,
            extra={
                **self.labels,
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "cost_usd": round(usage.cost_usd, 5),
                "seconds": round(seconds, 1),
            },
        )
