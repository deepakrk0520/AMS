"""OpenAI and AMS are replaced at the network level, so the tests need no key and cost nothing.

Everything above the network is real, also the OpenAI library.
"""

import json

import httpx2
import pytest
from fastapi.testclient import TestClient
from openai import AsyncOpenAI

from ams_ai.app import create_app
from ams_ai.config import Settings

AI_KEY = "test-ai-api-key-0123456789-0123456789"
INCIDENT_ID = "01a2cb32-8722-71d9-b2ee-9dae4ea676d7"

ANALYSIS = {
    "summary": "Payments fail because the provider does not answer",
    "evidence": ["The alert PaymentProviderFailing since 10:00"],
    "possible_causes": [{"cause": "Outage at the provider", "confidence": 0.8}],
    "next_steps": ["Check the status page of the provider"],
}

CONTEXT = {
    "service": {
        "id": "s1",
        "name": "shopsphere-api",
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
}


class FakeOpenAI:
    """Answers with `text`, or fails with `error_status`. Remembers the requests."""

    def __init__(self) -> None:
        self.text = json.dumps(ANALYSIS)
        self.status = "completed"
        self.content_type = "output_text"
        self.error_status = None
        self.requests = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(json.loads(request.content))
        if self.error_status:
            return httpx2.Response(self.error_status, json={"error": {"message": "secret details"}})
        if self.content_type == "refusal":
            content = {"type": "refusal", "refusal": "No"}
        else:
            content = {"type": "output_text", "text": self.text, "annotations": []}
        message = {"id": "m1", "type": "message", "role": "assistant", "status": self.status, "content": [content]}
        return httpx2.Response(
            200,
            json={
                "id": "r1",
                "object": "response",
                "created_at": 0,
                "model": "test",
                "status": self.status,
                "output": [message],
                "parallel_tool_calls": False,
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


class FakeAms:
    """AMS with one incident."""

    def __init__(self) -> None:
        self.created_at = "2026-12-01T10:00:00Z"
        self.error_status = None
        self.analyses = []
        self.keys = set()

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.keys.add(request.headers["X-API-Key"])
        if self.error_status:
            return httpx2.Response(self.error_status)
        path = request.url.path.removeprefix("/api/v1/ai/incidents")
        if path == "":
            waiting = [] if self.analyses else [{"id": INCIDENT_ID, "created_at": self.created_at}]
            return httpx2.Response(200, json=waiting)
        if path == f"/{INCIDENT_ID}/context":
            return httpx2.Response(200, json=CONTEXT)
        if path == f"/{INCIDENT_ID}/analyses":
            self.analyses.append(json.loads(request.content))
            return httpx2.Response(201, json={"id": "an1", **self.analyses[-1]})
        return httpx2.Response(404, json={"detail": "not found"})


@pytest.fixture
def openai():
    return FakeOpenAI()


@pytest.fixture
def ams():
    return FakeAms()


@pytest.fixture
def app(openai, ams):
    """The real application with simulated connections."""
    settings = Settings(OPENAI_API_KEY="test", AMS_AI_API_KEY=AI_KEY)
    openai_http = httpx2.AsyncClient(transport=httpx2.MockTransport(openai))
    ams_http = httpx2.AsyncClient(transport=httpx2.MockTransport(ams))
    return create_app(settings, AsyncOpenAI(api_key="test", http_client=openai_http, max_retries=0), ams_http)


@pytest.fixture
def client(app):
    """Sends requests to the application. Without "with", the watcher does not run."""
    return TestClient(app, headers={"X-API-Key": AI_KEY})
