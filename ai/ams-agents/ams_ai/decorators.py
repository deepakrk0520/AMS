"""Extra abilities for a LanguageModel. Each class wraps another one and looks like it from outside
(Decorator pattern), so they can be combined freely. app.py puts them together."""

import logging
import time
from collections.abc import Callable
from datetime import UTC, date, datetime

from prometheus_client import Counter, Histogram
from pydantic import BaseModel

from ams_ai.domain import Answer, LanguageModel, ModelUnavailable, UnusableAnswer, Usage
from ams_ai.prompts import Prompt

log = logging.getLogger(__name__)


class CircuitBreaker:
    """Stops asking for a while when the model fails again and again.

    closed: every question goes through. After `max_failures` in a row it opens.
    open: every question fails at once, without a request. After `pause` seconds the next one may try:
    if it works, the breaker closes again, otherwise it stays open for another pause.
    """

    def __init__(
        self,
        model: LanguageModel,
        max_failures: int = 3,
        pause: float = 60,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.model = model
        self.name = model.name
        self.max_failures = max_failures
        self.pause = pause
        self.clock = clock
        self.failures = 0
        self.retry_at = 0.0

    async def ask[T: BaseModel](self, prompt: Prompt, data: str, answer_type: type[T]) -> Answer[T]:
        if self.failures >= self.max_failures and self.clock() < self.retry_at:
            raise ModelUnavailable("Circuit breaker is open")
        try:
            answer = await self.model.ask(prompt, data, answer_type)
        except ModelUnavailable:
            self.failures += 1
            self.retry_at = self.clock() + self.pause
            raise
        except UnusableAnswer:
            self.failures = 0  # a bad answer still means that the model can be reached
            raise
        self.failures = 0
        return answer


class DailyBudget:
    """Refuses questions once today's money is spent. The day changes at midnight UTC."""

    def __init__(
        self, model: LanguageModel, limit_usd: float, today: Callable[[], date] = lambda: datetime.now(UTC).date()
    ) -> None:
        self.model = model
        self.name = model.name
        self.limit_usd = limit_usd
        self.today = today
        self.day = today()
        self.spent_usd = 0.0

    async def ask[T: BaseModel](self, prompt: Prompt, data: str, answer_type: type[T]) -> Answer[T]:
        if self.day != self.today():
            self.day = self.today()
            self.spent_usd = 0.0
        if self.spent_usd >= self.limit_usd:
            raise ModelUnavailable(f"The daily budget of ${self.limit_usd:.2f} is spent")
        try:
            answer = await self.model.ask(prompt, data, answer_type)
        except UnusableAnswer as error:
            if error.usage:
                self.spent_usd += error.usage.cost_usd
            raise
        self.spent_usd += answer.usage.cost_usd
        return answer


QUESTIONS = Counter("ams_ai_questions_total", "Questions to the language model", ["model", "outcome"])
TOKENS = Counter("ams_ai_tokens_total", "Tokens used", ["model", "direction"])
COST = Counter("ams_ai_cost_usd_total", "Cost in US dollars, at most", ["model"])
DURATION = Histogram(
    "ams_ai_question_seconds", "Time until the answer", ["model"], buckets=[1, 2, 5, 10, 20, 40, 60, 120, 240]
)


class Metered:
    """Writes a log line and Prometheus metrics for every question."""

    def __init__(self, model: LanguageModel) -> None:
        self.model = model
        self.name = model.name

    async def ask[T: BaseModel](self, prompt: Prompt, data: str, answer_type: type[T]) -> Answer[T]:
        start = time.perf_counter()
        try:
            answer = await self.model.ask(prompt, data, answer_type)
        except ModelUnavailable:
            self.record("unavailable", prompt, start)
            raise
        except UnusableAnswer as error:
            self.record("unusable", prompt, start, error.usage)
            raise
        self.record("answered", prompt, start, answer.usage)
        return answer

    def record(self, outcome: str, prompt: Prompt, start: float, usage: Usage | None = None) -> None:
        seconds = time.perf_counter() - start
        usage = usage or Usage(0, 0, 0)
        QUESTIONS.labels(self.name, outcome).inc()
        TOKENS.labels(self.name, "input").inc(usage.input_tokens)
        TOKENS.labels(self.name, "output").inc(usage.output_tokens)
        COST.labels(self.name).inc(usage.cost_usd)
        DURATION.labels(self.name).observe(seconds)
        log.info(
            "Language model: %s",
            outcome,
            extra={
                "model": self.name,
                "prompt": prompt.name,
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "cost_usd": round(usage.cost_usd, 5),
                "seconds": round(seconds, 1),
            },
        )
