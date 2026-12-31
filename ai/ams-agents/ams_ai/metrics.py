"""One log line and Prometheus metrics for every question to OpenAI."""

import logging
import time

from prometheus_client import Counter, Gauge, Histogram

from ams_ai.domain import NOTHING_USED, Usage

log = logging.getLogger(__name__)

QUESTIONS = Counter("ams_ai_questions_total", "Questions to the language model", ["agent", "model", "outcome"])
TOKENS = Counter("ams_ai_tokens_total", "Tokens used", ["agent", "model", "direction"])
COST = Counter("ams_ai_cost_usd_total", "Cost in US dollars, at most", ["agent", "model"])
BUDGET = Gauge("ams_ai_daily_budget_usd", "The most that one day may cost, in US dollars")
SPENT = Gauge("ams_ai_spent_today_usd", "What today has cost so far, since midnight UTC")
DURATION = Histogram(
    "ams_ai_question_seconds", "Time until the answer", ["agent", "model"], buckets=[1, 2, 5, 10, 20, 40, 60, 120, 240]
)


class Meter:
    def __init__(self, agent: str, model: str) -> None:
        self.labels = {"agent": agent, "model": model}

    def record(self, outcome: str, start: float, usage: Usage = NOTHING_USED) -> None:
        """`start` comes from time.perf_counter()."""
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
