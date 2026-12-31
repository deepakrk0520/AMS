"""The only place where the parts are created and connected (Composition Root)."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from fastapi import FastAPI
from openai import AsyncOpenAI

from ams_ai.adapters.ams_client import AmsClient
from ams_ai.adapters.openai_model import OpenAiModel
from ams_ai.analyzer import IncidentAnalyzer
from ams_ai.api import add_error_handlers, router
from ams_ai.config import Settings
from ams_ai.decorators import CircuitBreaker, DailyBudget, Metered
from ams_ai.domain import Incidents, LanguageModel
from ams_ai.logs import configure_logging
from ams_ai.watcher import Watcher


def create_model(settings: Settings, openai: AsyncOpenAI) -> LanguageModel:
    """From the inside out: OpenAI, then the breaker, then the budget, then the metrics for all of it."""
    model = OpenAiModel(openai, settings.model, settings.reasoning_effort, settings.max_output_tokens)
    return Metered(DailyBudget(CircuitBreaker(model), settings.daily_budget_usd))


def create_incidents(settings: Settings, http: httpx2.AsyncClient) -> Incidents:
    http.base_url = settings.ams_url
    http.headers["X-API-Key"] = settings.ams_api_key.get_secret_value()
    return AmsClient(http)


def create_app(settings: Settings, openai: AsyncOpenAI, ams_http: httpx2.AsyncClient) -> FastAPI:
    """The tests call this with simulated connections."""
    incidents = create_incidents(settings, ams_http)
    analyzer = IncidentAnalyzer(incidents, create_model(settings, openai))
    watcher = Watcher(incidents, analyzer, settings.wait_seconds)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.watcher_task = asyncio.create_task(watcher.run())
        yield
        app.state.watcher_task.cancel()
        await openai.close()
        await ams_http.aclose()

    app = FastAPI(
        title="AI AMS - AI backend", version="0.1.0", description="Analyses the incidents of AMS.", lifespan=lifespan
    )
    app.state.analyzer = analyzer
    app.state.api_key = settings.ams_api_key.get_secret_value()
    app.include_router(router)
    add_error_handlers(app)
    return app


def production_app() -> FastAPI:
    """Uvicorn starts this one."""
    configure_logging()
    settings = Settings()
    openai = AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value(), timeout=180, max_retries=2)
    return create_app(settings, openai, httpx2.AsyncClient(timeout=10))
