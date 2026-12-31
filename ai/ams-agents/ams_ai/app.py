"""The only place where the parts are created and connected (Composition Root)."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager

import httpx2
from fastapi import FastAPI
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.base import BaseCheckpointSaver

from ams_ai.adapters.ams_client import AmsClient
from ams_ai.adapters.memory import postgres_memory
from ams_ai.adapters.openai_model import OpenAiErrors, create_chat_model
from ams_ai.adapters.telemetry import PrometheusAndLoki
from ams_ai.agents import create_agents
from ams_ai.agents.agent import AgentFactory
from ams_ai.agents.middleware import CircuitBreaker, DailyBudget
from ams_ai.api import add_error_handlers, router
from ams_ai.config import Settings
from ams_ai.domain import Incidents
from ams_ai.investigator import Investigator
from ams_ai.logs import configure_logging
from ams_ai.watcher import Watcher
from ams_ai.workflow import Workflow

WORKFLOW_VERSION = "investigation_v1"


def create_agent_factory(settings: Settings, chat_model: ChatOpenAI) -> AgentFactory:
    """The order of the protection: first the budget, then the breaker, then OpenAI's errors are translated."""
    errors = OpenAiErrors(settings.model)
    protection = [DailyBudget(settings.daily_budget_usd, errors.usage_of), CircuitBreaker(), errors]
    return AgentFactory(chat_model, settings.model, errors.usage_of, protection)


def create_incidents(settings: Settings, http: httpx2.AsyncClient) -> Incidents:
    http.base_url = settings.ams_url
    http.headers["X-API-Key"] = settings.ams_api_key.get_secret_value()
    return AmsClient(http)


def create_app(
    settings: Settings,
    chat_model: ChatOpenAI,
    ams_http: httpx2.AsyncClient,
    telemetry_http: httpx2.AsyncClient,
    open_memory: AbstractAsyncContextManager[BaseCheckpointSaver],
) -> FastAPI:
    """The tests call this with simulated connections."""
    incidents = create_incidents(settings, ams_http)
    telemetry = PrometheusAndLoki(telemetry_http, settings.prometheus_url, settings.loki_url)
    agents = create_agents(create_agent_factory(settings, chat_model), telemetry)
    workflow = Workflow(incidents, agents, author=f"{settings.model}, {WORKFLOW_VERSION}")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with ams_http, telemetry_http, open_memory as memory:
            app.state.investigator = Investigator(workflow, memory)
            watcher = Watcher(incidents, app.state.investigator, settings.wait_seconds)
            app.state.watcher_task = asyncio.create_task(watcher.run())
            yield
            app.state.watcher_task.cancel()
            await asyncio.wait([app.state.watcher_task])

    app = FastAPI(
        title="AI AMS - AI backend",
        version="0.1.0",
        description="Investigates the incidents of AMS.",
        lifespan=lifespan,
    )
    app.state.api_key = settings.ams_api_key.get_secret_value()
    app.include_router(router)
    add_error_handlers(app)
    return app


def production_app() -> FastAPI:
    """Uvicorn starts this one."""
    configure_logging()
    settings = Settings()
    chat_model = create_chat_model(
        settings.openai_api_key.get_secret_value(),
        settings.model,
        settings.reasoning_effort,
        settings.max_output_tokens,
    )
    return create_app(
        settings,
        chat_model,
        ams_http=httpx2.AsyncClient(timeout=10),
        telemetry_http=httpx2.AsyncClient(timeout=10),
        open_memory=postgres_memory(settings.database_url.get_secret_value()),
    )
