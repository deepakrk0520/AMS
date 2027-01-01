"""OpenAI, AMS, Prometheus and Loki are replaced at the network level, so the tests need no key and cost
nothing. Everything above the network is real, also LangChain, LangGraph and the MCP server.
"""

import json
import os
import re
from contextlib import asynccontextmanager

import httpx2
import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver
from mcp import Client
from testcontainers.community.postgres import PostgresContainer

from ams_ai.adapters.database import serializer
from ams_ai.adapters.openai_model import create_chat_model
from ams_ai.app import create_app
from ams_ai.config import Settings
from ams_ai.domain import Passage
from ams_ai.ledger import MemoryLedger
from ams_mcp.adapters.loki import Loki
from ams_mcp.adapters.prometheus import Prometheus
from ams_mcp.server import create_server

MCP_KEY = "test-mcp-api-key-0123456789-0123456789"
AI_KEY = "test-ai-api-key-0123456789-0123456789"
INCIDENT_ID = "01a2cb32-8722-71d9-b2ee-9dae4ea676d7"
URL = f"/api/v1/incidents/{INCIDENT_ID}/analyses"

EVIDENCE = {"findings": [{"fact": "The provider does not answer since 10:00", "source": "logs of api"}]}
NOTHING = {"findings": []}
SPECIALISTS = ["database", "logs", "metrics"]
DIAGNOSIS = {
    "summary": "Payments fail because the provider does not answer",
    "possible_causes": [{"cause": "Outage at the provider", "confidence": 0.8}],
    "supporting_findings": [1],
    "used_knowledge": [1],
    "causal_chain": ["The provider is down", "Payments fail"],
    "open_questions": [],
}
PLAN = {
    "next_steps": ["Check the status page of the provider"],
    "actions": [
        {
            "kind": "CONFIGURATION",
            "target": None,
            "title": "Switch to the second provider",
            "reason": "It still works",
            "risk": "MEDIUM",
        }
    ],
    "used_knowledge": [1, 2],
}

CONTEXT = {
    "service": {
        "id": "s1",
        "name": "order-service",
        "description": "The shop",
        "owner": "Omar",
        "health_url": "http://api:8080",
        "status": "UP",
        "last_checked_at": "2026-12-31T10:00:00Z",
    },
    "incident": {
        "id": INCIDENT_ID,
        "title": "Payments fail",
        "description": "",
        "severity": "CRITICAL",
        "status": "INVESTIGATING",
        "created_at": "2026-12-31T10:00:00Z",
        "resolved_at": None,
        "assignee": {"id": "u1", "name": "Omar"},
        "analyses": [],
        "alerts": [
            {
                "id": "a1",
                "name": "PaymentProviderFailing",
                "summary": "Payments are failing",
                "severity": "CRITICAL",
                "status": "FIRING",
                "labels": {},
                "starts_at": "2026-12-31T10:00:00Z",
                "ends_at": None,
            }
        ],
    },
    "health_checks": [],
    "timeline": [
        {
            "id": "t1",
            "created_at": "2026-12-31T10:01:00Z",
            "actor": "omar@example.com",
            "action": "incident.commented",
            "entity_id": INCIDENT_ID,
            "details": {"text": "Customers are calling"},
        }
    ],
    "earlier_incidents": [
        {
            "title": "Payments failed last week",
            "severity": "CRITICAL",
            "created_at": "2026-12-24T10:00:00Z",
            "resolved_at": "2026-12-24T11:00:00Z",
            "analyses": [{"summary": "Provider outage", "possible_causes": [], "evidence": [], "model": "x"}],
        }
    ],
    "root_cause_hints": {"suspects": [], "pattern": {"alerts": [], "earlier_occurrences": 3}},
    "runnable_actions": [],
    "earlier_decisions": [
        {
            "title": "Restart the API",
            "risk": "MEDIUM",
            "status": "REJECTED",
            "comment": "Did not help",
            "decided_by": "omar@example.com",
        }
    ],
}


class FakeOpenAI:
    """Plays all agents. A test can put other answers into `answers`, one for each question.

    An answer is a dict, a list of tool calls, or an HTTP status for an error.
    """

    def __init__(self) -> None:
        """Only the specialist for logs finds something."""
        self.answers = {"logs": [[("search_logs", {"container": "api", "text": "provider"})], EVIDENCE]}
        self.answers |= {"metrics": [NOTHING], "database": [NOTHING]}
        self.answers |= {"Diagnosis": [DIAGNOSIS], "Plan": [PLAN]}
        self.status = "completed"
        self.requests = []

    @property
    def agents(self) -> list[str]:
        return [agent_of(request) for request in self.requests]

    def asked(self, agent: str) -> list[dict]:
        """The requests of one agent. Three of them work at the same time, so the order of all requests can change."""
        return [request for request in self.requests if agent_of(request) == agent]

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        answers = self.answers[agent_of(body)]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]  # the last one is repeated
        if isinstance(answer, int):
            return httpx2.Response(answer, json={"error": {"message": "secret details"}})
        if isinstance(answer, list):
            output = [
                {
                    "id": f"fc{n}",
                    "type": "function_call",
                    "call_id": f"c{len(self.requests)}-{n}",
                    "name": name,
                    "arguments": json.dumps(args),
                }
                for n, (name, args) in enumerate(answer)
            ]
        else:
            text = answer if isinstance(answer, str) else json.dumps(answer)
            content = [{"type": "output_text", "text": text, "annotations": []}]
            output = [{"id": "m1", "type": "message", "role": "assistant", "status": self.status, "content": content}]
        return httpx2.Response(
            200,
            json={
                "id": f"r{len(self.requests)}",  # LangGraph replaces a message with the same id
                "object": "response",
                "created_at": 0,
                "model": "test",
                "status": self.status,
                "output": output,
                "parallel_tool_calls": True,
                "tool_choice": "auto",
                "tools": [],
                "usage": {
                    "input_tokens": 1000,
                    "output_tokens": 500,
                    "total_tokens": 1500,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens_details": {"reasoning_tokens": 0},
                },
            },
        )


def agent_of(request: dict) -> str:
    """The name of the form, or of the specialist."""
    form = request["text"]["format"]["name"]
    if form != "Evidence":
        return form
    return re.search(r"You are the specialist for (?:the )?(\w+)", str(request["input"]))[1]


class FakeAms:
    """AMS with one incident."""

    def __init__(self) -> None:
        self.error_status = None
        self.results = []
        self.keys = set()

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.keys.add(request.headers["X-API-Key"])
        path = request.url.path.removeprefix("/api/v1/ai/incidents")
        if path == "":
            waiting = [] if self.results else [{"id": INCIDENT_ID, "created_at": "2026-12-01T10:00:00Z"}]
            return httpx2.Response(200, json=waiting)
        if path == "/finished":
            return httpx2.Response(200, json=[])
        if path == f"/{INCIDENT_ID}/context":
            return httpx2.Response(200, json=CONTEXT)
        if path == f"/{INCIDENT_ID}/investigation":
            if self.error_status:
                return httpx2.Response(self.error_status)
            self.results.append(json.loads(request.content))
            return httpx2.Response(201, json={"id": "an1", **self.results[-1]["analysis"]})
        return httpx2.Response(404, json={"detail": "not found"})


class FakeTelemetry:
    """Prometheus and Loki."""

    def __init__(self) -> None:
        self.error_status = None
        self.requests = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if self.error_status:
            return httpx2.Response(self.error_status, text="parse error at char 5")
        match request.url.path:
            case "/api/v1/label/__name__/values":
                data = ["http_requests", "shopsphere_payment_charge_seconds", "redis_up"]
            case "/api/v1/query_range":
                data = {"result": [{"metric": {"job": "api"}, "values": [[1798711200, "0.5"]]}]}
            case "/api/v1/query":
                data = {"result": [{"metric": {"job": "redis"}, "value": [1798711200, "0"]}]}
            case "/loki/api/v1/label/service/values":
                data = ["api", "redis"]
            case "/loki/api/v1/query_range":
                if request.url.params["query"].startswith("sum("):
                    data = {"result": [{"metric": {}, "values": [[1798711200, "7"]]}]}
                    return httpx2.Response(200, json={"data": data})
                line = "Provider did not answer. Customer: ada@example.com"
                data = {"result": [{"stream": {}, "values": [["1798711200000000000", line]]}]}
        return httpx2.Response(200, json={"data": data})


def passage(title: str, text: str = "Text") -> Passage:
    return Passage(document_id=title, title=title, section="Solutions", text=text)


class FakeKnowledge:
    """Implements the port KnowledgeBase. The first search is about the symptoms, the second about the cause."""

    def __init__(self) -> None:
        self.answers = [[passage("Runbook: Payments")], [passage("Runbook: Payments"), passage("Incident: Outage")]]
        self.questions = []
        self.fingerprint_of = {}
        self.saved = []

    async def search(self, text, limit=5):
        self.questions.append(text)
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]

    async def fingerprints(self, kind):
        return {id: value for id, value in self.fingerprint_of.items() if id.startswith(kind)}

    async def save(self, document, fingerprint, passages):
        self.fingerprint_of[document.id] = fingerprint
        self.saved.append(document.id)

    async def remove(self, document_ids):
        for id in list(document_ids):
            del self.fingerprint_of[id]


@pytest.fixture
def knowledge():
    return FakeKnowledge()


@pytest.fixture
def openai():
    return FakeOpenAI()


@pytest.fixture
def ams():
    return FakeAms()


@pytest.fixture
def telemetry():
    return FakeTelemetry()


class FakeShopDatabase:
    """Implements the part of the port ShopDatabase that the tests need. test_shop_database.py tests the real one."""

    async def blockers(self):
        return [{"waiting_pid": 412, "holder_pid": 377, "holder_application": "nightly-report"}]


@pytest.fixture
def mcp_server(telemetry):
    """The real MCP server. The client talks to it in the same process."""
    http = network(telemetry)
    return create_server(Prometheus(http, "http://prometheus"), Loki(http, "http://loki"), FakeShopDatabase())


@pytest.fixture
def memory():
    return InMemorySaver(serde=serializer())


@pytest.fixture
def ledger():
    return MemoryLedger()


@pytest.fixture
def start_app(openai, ams, mcp_server, memory, knowledge, ledger):
    """Builds the real application with simulated connections. Each call is like a restart of the service."""

    def start(**settings) -> TestClient:
        settings = Settings(OPENAI_API_KEY="test", AMS_AI_API_KEY=AI_KEY, AMS_MCP_API_KEY=MCP_KEY, **settings)
        chat_model = create_chat_model(
            "test",
            settings.model,
            settings.reasoning_effort,
            settings.max_output_tokens,
            max_retries=0,
            http_async_client=network(openai),
        )
        app = create_app(
            settings,
            {settings.model: chat_model},
            network(ams),
            lambda: Client(mcp_server),
            database(memory, knowledge, ledger),
        )
        return TestClient(app, headers={"X-API-Key": AI_KEY})

    return start


@pytest.fixture(scope="session")
def url():
    """A real PostgreSQL with pgvector. In Jenkins, TEST_DATABASE_URL names a ready one."""
    if "TEST_DATABASE_URL" in os.environ:
        yield os.environ["TEST_DATABASE_URL"]
    else:
        with PostgresContainer("pgvector/pgvector:1.0.0-pg16", driver=None) as postgres:
            yield postgres.get_connection_url()


def network(fake) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(transport=httpx2.MockTransport(fake))


@asynccontextmanager
async def database(memory, knowledge, ledger):
    yield memory, knowledge, ledger


@pytest.fixture
def client(start_app):
    """The watcher runs, but every incident is too new for it, so only the test starts investigations."""
    with start_app(wait_seconds=10**9) as client:
        yield client
