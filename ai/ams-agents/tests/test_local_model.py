"""The adapter for a free model on this computer, with a simulated server."""

import asyncio
import json

import httpx2
from conftest import EVIDENCE, network
from openai import AsyncOpenAI

from ams_ai.adapters.local_model import DIMENSIONS, FormAfterTools, LocalEmbeddings, create_local_model
from ams_ai.adapters.openai_model import OpenAiErrors
from ams_ai.adapters.openai_prices import EmbeddingModel, ModelName
from ams_ai.agents.agent import AgentFactory, ConnectedModel
from ams_ai.domain import Evidence
from ams_ai.ledger import MemoryLedger


class FakeServer:
    """Calls a tool, then has seen enough, and fills in the form when it is asked for one."""

    def __init__(self) -> None:
        self.requests = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        message = {"role": "assistant", "content": "I have seen enough"}
        if "response_format" in body:
            message["content"] = json.dumps(EVIDENCE)
        elif len(self.requests) == 1:
            function = {"name": "look", "arguments": "{}"}
            message |= {"content": None, "tool_calls": [{"id": "1", "type": "function", "function": function}]}
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
        choice = {"index": 0, "message": message, "finish_reason": "stop"}
        return httpx2.Response(200, json={"id": "1", "model": "x", "choices": [choice], "usage": usage})


def test_the_form_is_asked_for_after_the_tools():
    def look() -> str:
        """Look at the shop"""
        return "The provider does not answer"

    server, ledger = FakeServer(), MemoryLedger()
    model = create_local_model("http://local/v1", ModelName.LOCAL, "low", 1000, http_async_client=network(server))
    errors = OpenAiErrors(ModelName.LOCAL)
    connected = ConnectedModel(ModelName.LOCAL, model, errors.usage_of, [errors, FormAfterTools()])
    factory = AgentFactory([connected], ledger)
    reply = asyncio.run(factory.create("collect_logs_v1", Evidence, [look]).run({}))

    assert reply.answer == Evidence(**EVIDENCE)
    assert [(bool(body.get("tools")), "response_format" in body) for body in server.requests] == [
        (True, False),
        (True, False),
        (False, True),
    ]
    assert "maxLength" not in json.dumps(server.requests[-1]["response_format"])
    usage = [(usage.input_tokens, usage.output_tokens, usage.cost_usd) for _, _, usage in ledger.entries]
    assert usage == [(100, 10, 0), (200, 20, 0)]  # the second entry contains two requests


def test_short_vectors_are_filled_with_zeros():
    def answer(request: httpx2.Request) -> httpx2.Response:
        data = [{"index": 0, "object": "embedding", "embedding": [0.5, 0.5]}]
        return httpx2.Response(200, json={"object": "list", "data": data, "model": "x", "usage": USAGE})

    client = AsyncOpenAI(api_key="test", base_url="http://local/v1", http_client=network(answer))
    [vector] = asyncio.run(LocalEmbeddings(client, EmbeddingModel.LOCAL).embed(["a"]))
    assert len(vector) == DIMENSIONS
    assert vector[:3] == [0.5, 0.5, 0]


USAGE = {"prompt_tokens": 1, "total_tokens": 1}
