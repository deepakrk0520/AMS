"""Each decorator is tested alone, around a very simple model."""

import asyncio
from datetime import date

import pytest

from ams_ai.decorators import CircuitBreaker, DailyBudget
from ams_ai.domain import Analysis, Answer, ModelUnavailable, UnusableAnswer, Usage
from ams_ai.prompts import Prompt


class StubModel:
    """Every answer costs one dollar. Set `error` to make it fail."""

    name = "stub"

    def __init__(self):
        self.error = None
        self.calls = 0

    async def ask(self, prompt, data, answer_type):
        self.calls += 1
        if self.error:
            raise self.error
        return Answer("fine", Usage(1, 1, 1.0))


def ask(model):
    return asyncio.run(model.ask(Prompt("p", ""), "", Analysis)).content


def ask_and_fail(model, error=ModelUnavailable):
    with pytest.raises(error) as failure:
        ask(model)
    return str(failure.value)


@pytest.fixture
def stub():
    return StubModel()


def test_the_breaker_opens_after_three_failures_and_closes_after_a_success(stub):
    now = 0
    breaker = CircuitBreaker(stub, max_failures=3, pause=60, clock=lambda: now)
    stub.error = ModelUnavailable("timeout")
    for _ in range(3):
        assert ask_and_fail(breaker) == "timeout"
    assert ask_and_fail(breaker) == "Circuit breaker is open"
    assert stub.calls == 3

    now = 61  # one trial is allowed, fails, and opens the breaker again
    assert ask_and_fail(breaker) == "timeout"
    assert ask_and_fail(breaker) == "Circuit breaker is open"

    now = 122
    stub.error = None
    assert ask(breaker) == ask(breaker) == "fine"


def test_unusable_answers_do_not_open_the_breaker(stub):
    breaker = CircuitBreaker(stub, max_failures=1)
    stub.error = UnusableAnswer("nonsense")
    ask_and_fail(breaker, UnusableAnswer)
    stub.error = None
    assert ask(breaker) == "fine"


def test_the_budget_ends_and_starts_again_the_next_day(stub):
    today = date(2026, 12, 31)
    budget = DailyBudget(stub, limit_usd=2, today=lambda: today)
    ask(budget)
    ask(budget)
    assert "budget" in ask_and_fail(budget)
    assert stub.calls == 2

    today = date(2027, 1, 1)
    assert ask(budget) == "fine"


def test_unusable_answers_count_for_the_budget(stub):
    budget = DailyBudget(stub, limit_usd=1)
    stub.error = UnusableAnswer("cut off", Usage(1, 1, 1.0))
    ask_and_fail(budget, UnusableAnswer)
    assert "budget" in ask_and_fail(budget)
