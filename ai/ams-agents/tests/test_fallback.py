"""A second model answers when the first one is not available. Both are simulated at the network."""

import asyncio
import json

import httpx2
import pytest
from conftest import EVIDENCE, FakeOpenAI, network
from langchain_core.tools import tool

from ams_ai.adapters.local_model import create_local_model
from ams_ai.adapters.openai_model import create_chat_model
from ams_ai.adapters.openai_prices import ModelName
from ams_ai.agents.agent import Agent
from ams_ai.app import connect_models, create_agent_factory
from ams_ai.config import Settings
from ams_ai.domain import Evidence, ModelUnavailable, UnusableAnswer, Usage
from ams_ai.ledger import MemoryLedger


class FakeLocalModel:
    """Fills in the form at once."""

    def __init__(self) -> None:
        self.requests = []
        self.status = 200

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        message = {"role": "assistant", "content": json.dumps(EVIDENCE)}
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
        choice = {"index": 0, "message": message, "finish_reason": "stop"}
        return httpx2.Response(self.status, json={"id": "1", "model": "x", "choices": [choice], "usage": usage})


@tool
def search_logs(container: str, text: str) -> str:
    """Search the logs"""
    return "The provider does not answer"


@pytest.fixture
def local():
    return FakeLocalModel()


@pytest.fixture
def settings():
    keys = {"OPENAI_API_KEY": "test", "AMS_AI_API_KEY": "x" * 32, "AMS_MCP_API_KEY": "x" * 32}
    return Settings(**keys, fallback_model=ModelName.LOCAL)


@pytest.fixture
def agent(openai, local, ledger, settings) -> Agent[Evidence]:
    models = {
        ModelName.SOL: create_chat_model(
            "test", ModelName.SOL, "low", 1000, max_retries=0, http_async_client=network(openai)
        ),
        ModelName.LOCAL: create_local_model(
            "http://local/v1", ModelName.LOCAL, "low", 1000, max_retries=0, http_async_client=network(local)
        ),
    }
    return create_agent_factory(settings, models, ledger).create("collect_logs_v1", Evidence, [search_logs])


def run(agent):
    return asyncio.run(agent.run({}))


def test_the_second_model_is_not_asked_while_the_first_one_works(agent, local):
    reply = run(agent)
    assert reply.answer == Evidence(**EVIDENCE)
    assert reply.warnings == []
    assert local.requests == []


def test_the_second_model_goes_on_in_the_middle_of_a_conversation(
    agent, openai: FakeOpenAI, local, ledger: MemoryLedger
):
    openai.answers["logs"] = [[("search_logs", {"container": "api", "text": "x"})], 503]
    reply = run(agent)
    assert reply.answer == Evidence(**EVIDENCE)
    assert reply.warnings == ["The main model was not available, so ai/qwen3.5:9b has answered."]
    # It gets to see what the first model has asked and found out.
    assert [message["role"] for message in local.requests[0]["messages"]] == ["system", "user", "assistant", "tool"]
    # Each model is counted with its own price.
    assert [usage.cost_usd > 0 for _, _, usage in ledger.entries] == [True, False]


def test_the_free_model_works_when_the_money_is_spent(agent, openai, local, ledger):
    asyncio.run(ledger.add("earlier", "x", Usage(1, 1, 2.0)))
    assert run(agent).answer == Evidence(**EVIDENCE)
    assert openai.requests == []


def test_after_three_failures_the_first_model_is_left_alone(agent, openai, local):
    openai.answers["logs"] = [503]
    for _ in range(4):
        run(agent)
    assert len(openai.requests) == 3
    assert len(local.requests) == 8  # two for each run: the local model fills in the form separately


def test_a_bad_answer_is_not_an_outage(agent, openai, local):
    openai.answers["logs"] = ["nonsense"]
    with pytest.raises(UnusableAnswer):
        run(agent)
    assert local.requests == []


def test_when_both_fail_the_investigation_has_to_wait(agent, openai, local):
    openai.answers["logs"] = [503]
    local.status = 503
    with pytest.raises(ModelUnavailable):
        run(agent)


def test_the_models_come_from_the_settings(settings):
    assert list(connect_models(settings)) == [ModelName.SOL, ModelName.LOCAL]
    assert list(connect_models(settings.model_copy(update={"fallback_model": None}))) == [ModelName.SOL]


def test_an_empty_variable_means_no_fallback(monkeypatch):
    """Docker Compose passes an empty text if the variable is not set."""
    monkeypatch.setenv("AI_FALLBACK_MODEL", "")
    keys = {"OPENAI_API_KEY": "test", "AMS_AI_API_KEY": "x" * 32, "AMS_MCP_API_KEY": "x" * 32}
    assert Settings(**keys).fallback_model is None
