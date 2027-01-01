"""The only place where the parts are created and connected (Composition Root)."""

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

import httpx2
from fastapi import FastAPI
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.base import BaseCheckpointSaver
from mcp import Client
from openai import AsyncOpenAI
from starlette.types import Scope

from ams_ai.adapters.ams_client import AmsClient
from ams_ai.adapters.database import open_database
from ams_ai.adapters.http_reranker import HttpReranker
from ams_ai.adapters.local_model import FormAfterTools, LocalEmbeddings, create_local_model
from ams_ai.adapters.mcp_tools import McpTools, connect_to
from ams_ai.adapters.openai_embeddings import OpenAiEmbeddings
from ams_ai.adapters.openai_model import OpenAiErrors, create_chat_model
from ams_ai.adapters.openai_prices import EmbeddingModel, ModelName
from ams_ai.agents import create_agents
from ams_ai.agents.agent import AgentFactory, ConnectedModel
from ams_ai.agents.middleware import CircuitBreaker, DailyBudget
from ams_ai.agents.tools import MCP_TOOLS
from ams_ai.api import add_error_handlers, router
from ams_ai.config import Settings
from ams_ai.domain import Embeddings, Incidents, KnowledgeBase, Ledger, Reranker
from ams_ai.investigator import Investigator
from ams_ai.knowledge.ingestion import Ingestion
from ams_ai.knowledge.reranking import RerankedKnowledge
from ams_ai.knowledge.sources import FinishedIncidents, Runbooks
from ams_ai.watcher import Watcher
from ams_ai.workflow import Workflow
from ams_common.logs import configure_logging
from ams_common.tracing import configure_tracing

WORKFLOW_VERSION = "investigation_v8"

type ChatModels = dict[ModelName, ChatOpenAI]  # the main model first, then the one that stands in for it


def connect_models(settings: Settings) -> ChatModels:
    wanted = [settings.model, settings.fallback_model] if settings.fallback_model else [settings.model]
    return {model: connect_model(settings, model) for model in wanted}


def connect_model(settings: Settings, model: ModelName) -> ChatOpenAI:
    if model == ModelName.LOCAL:
        return create_local_model(
            settings.local_model_url, model, settings.reasoning_effort, settings.max_output_tokens
        )
    key = settings.openai_api_key.get_secret_value()
    return create_chat_model(key, model, settings.reasoning_effort, settings.max_output_tokens)


def connect_embeddings(settings: Settings) -> Embeddings:
    if settings.embedding_model == EmbeddingModel.LOCAL:
        client = AsyncOpenAI(base_url=settings.local_model_url, api_key="not-needed", timeout=120)
        return LocalEmbeddings(client, settings.embedding_model)
    client = AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value(), timeout=30)
    return OpenAiEmbeddings(client, settings.embedding_model)


def connect_reranker(settings: Settings) -> Reranker | None:
    if settings.reranker_model is None:
        return None
    return HttpReranker(httpx2.AsyncClient(timeout=30), settings.reranker_url, settings.reranker_model)


def create_agent_factory(settings: Settings, chat_models: ChatModels, ledger: Ledger) -> AgentFactory:
    models = [protect(model, chat, settings, ledger) for model, chat in chat_models.items()]
    return AgentFactory(models, ledger, settings.trace_content)


def protect(model: ModelName, chat: ChatOpenAI, settings: Settings, ledger: Ledger) -> ConnectedModel:
    """The order of the protection: first the budget, then the breaker, then OpenAI's errors are translated."""
    errors = OpenAiErrors(model)
    if model == ModelName.LOCAL:  # costs nothing, so it also answers when the budget is spent
        return ConnectedModel(model, chat, errors.usage_of, [CircuitBreaker(), errors, FormAfterTools()])
    budget = DailyBudget(settings.daily_budget_usd, ledger)
    return ConnectedModel(model, chat, errors.usage_of, [budget, CircuitBreaker(), errors])


def create_incidents(settings: Settings, http: httpx2.AsyncClient) -> Incidents:
    http.base_url = settings.ams_url
    http.headers["X-API-Key"] = settings.ams_api_key.get_secret_value()
    return AmsClient(http)


def is_routine(scope: Scope) -> bool:
    return scope["path"] in ("/metrics", "/api/v1/health")


def create_app(
    settings: Settings,
    chat_models: ChatModels,
    ams_http: httpx2.AsyncClient,
    connect_mcp: Callable[[], Client],
    database: AbstractAsyncContextManager[tuple[BaseCheckpointSaver, KnowledgeBase, Ledger]],
    reranker: Reranker | None = None,
) -> FastAPI:
    """The tests call this with simulated connections."""
    incidents = create_incidents(settings, ams_http)
    toolbox = McpTools(connect_mcp, MCP_TOOLS)
    sources = [Runbooks(settings.runbooks_path), FinishedIncidents(incidents)]

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with ams_http, database as (memory, knowledge, ledger):
            app.state.ledger = ledger
            if reranker:
                knowledge = RerankedKnowledge(knowledge, reranker)
            agents = create_agents(create_agent_factory(settings, chat_models, ledger), toolbox, knowledge)
            workflow = Workflow(incidents, knowledge, agents, author=f"{settings.model}, {WORKFLOW_VERSION}")
            app.state.investigator = Investigator(workflow, memory)
            watcher = Watcher(incidents, app.state.investigator, settings.wait_seconds)
            ingestion = Ingestion(sources, knowledge, settings.embedding_model)

            app.state.watcher_task = asyncio.create_task(watcher.run())
            tasks = [app.state.watcher_task, asyncio.create_task(ingestion.run_forever())]
            yield
            for task in tasks:
                task.cancel()
            await asyncio.wait(tasks)

    app = FastAPI(
        title="AI AMS - AI backend",
        version="0.1.0",
        description="Investigates the incidents of AMS.",
        lifespan=lifespan,
        # FastAPI creates a span for each request. Docker and Prometheus ask so often that they would hide the rest.
        telemetry={"operation_spans": False, "exclude": is_routine},
    )
    app.state.api_key = settings.ams_api_key.get_secret_value()
    app.include_router(router)
    add_error_handlers(app)
    return app


def production_app() -> FastAPI:
    """Uvicorn starts this one."""
    configure_logging()
    configure_tracing()
    settings = Settings()
    mcp_headers = {"Authorization": f"Bearer {settings.mcp_api_key.get_secret_value()}"}
    mcp_http = httpx2.AsyncClient(headers=mcp_headers, timeout=30)
    return create_app(
        settings,
        connect_models(settings),
        ams_http=httpx2.AsyncClient(timeout=10),
        connect_mcp=connect_to(settings.mcp_url, mcp_http),
        database=open_database(settings.database_url.get_secret_value(), connect_embeddings(settings)),
        reranker=connect_reranker(settings),
    )
