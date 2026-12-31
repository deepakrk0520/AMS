"""The protection is tested alone, around a very simple model."""

import asyncio
from datetime import date

import pytest
from langchain.agents.middleware import ModelResponse
from langchain_core.messages import AIMessage

from ams_ai.agents.middleware import CircuitBreaker, DailyBudget
from ams_ai.domain import ModelUnavailable, UnusableAnswer, Usage

ONE_DOLLAR = Usage(1, 1, 1.0)


class StubModel:
    """Set `error` to make it fail."""

    def __init__(self):
        self.error = None
        self.calls = 0

    async def __call__(self, request):
        self.calls += 1
        if self.error:
            raise self.error
        return ModelResponse([AIMessage("fine")])


def ask(middleware, model):
    return asyncio.run(middleware.awrap_model_call(None, model)).result[0].content


def ask_and_fail(middleware, model, error=ModelUnavailable):
    with pytest.raises(error) as failure:
        ask(middleware, model)
    return str(failure.value)


@pytest.fixture
def model():
    return StubModel()


def test_the_breaker_opens_after_three_failures_and_closes_after_a_success(model):
    now = 0
    breaker = CircuitBreaker(max_failures=3, pause=60, clock=lambda: now)
    model.error = ModelUnavailable("timeout")
    for _ in range(3):
        assert ask_and_fail(breaker, model) == "timeout"
    assert ask_and_fail(breaker, model) == "Circuit breaker is open"
    assert model.calls == 3

    now = 61  # one trial is allowed, fails, and opens the breaker again
    assert ask_and_fail(breaker, model) == "timeout"
    assert ask_and_fail(breaker, model) == "Circuit breaker is open"

    now = 122
    model.error = None
    assert ask(breaker, model) == ask(breaker, model) == "fine"


def test_unusable_answers_do_not_open_the_breaker(model):
    breaker = CircuitBreaker(max_failures=1)
    model.error = UnusableAnswer("nonsense")
    ask_and_fail(breaker, model, UnusableAnswer)
    model.error = None
    assert ask(breaker, model) == "fine"


def test_the_budget_ends_and_starts_again_the_next_day(model):
    today = date(2026, 12, 31)
    budget = DailyBudget(2, lambda answer: ONE_DOLLAR, today=lambda: today)
    ask(budget, model)
    ask(budget, model)
    assert "budget" in ask_and_fail(budget, model)
    assert model.calls == 2

    today = date(2027, 1, 1)
    assert ask(budget, model) == "fine"


def test_unusable_answers_count_for_the_budget(model):
    budget = DailyBudget(1, lambda answer: ONE_DOLLAR)
    model.error = UnusableAnswer("cut off", ONE_DOLLAR)
    ask_and_fail(budget, model, UnusableAnswer)
    assert "budget" in ask_and_fail(budget, model)
