"""The MCP server as a web application (Composition Root)."""

import secrets
from collections.abc import AsyncIterator, Iterable
from contextlib import AbstractAsyncContextManager, AsyncExitStack, asynccontextmanager

import boto3
import httpx2
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.types import ASGIApp, Receive, Scope, Send

from ams_common.logs import configure_logging
from ams_common.tracing import configure_tracing
from ams_mcp.adapters.cloudwatch import CloudWatchLogs
from ams_mcp.adapters.loki import Loki
from ams_mcp.adapters.prometheus import Prometheus
from ams_mcp.adapters.shop_database import PostgresShopDatabase, create_pool
from ams_mcp.config import Settings
from ams_mcp.server import create_server


class BearerKey:
    """Lets only requests with the right key through: `Authorization: Bearer <key>`."""

    def __init__(self, app: ASGIApp, key: str) -> None:
        self.app = app
        self.expected = f"Bearer {key}".encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            sent = dict(scope["headers"]).get(b"authorization", b"")
            if not secrets.compare_digest(sent, self.expected):
                refusal = JSONResponse({"detail": "Invalid API key"}, 401, {"WWW-Authenticate": "Bearer"})
                return await refusal(scope, receive, send)
        await self.app(scope, receive, send)


def health(request: Request) -> JSONResponse:
    """Only about this server. It has to run above all while other systems are down."""
    return JSONResponse({"status": "UP"})


def metrics(request: Request) -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def create_app(
    settings: Settings, server: MCPServer, resources: Iterable[AbstractAsyncContextManager] = ()
) -> Starlette:
    mcp_app = server.streamable_http_app(
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=settings.allowed_hosts),
    )

    @asynccontextmanager
    async def lifespan(app: Starlette) -> AsyncIterator[None]:
        async with AsyncExitStack() as open_resources, mcp_app.router.lifespan_context(mcp_app):
            for resource in resources:
                await open_resources.enter_async_context(resource)
            yield

    protected = BearerKey(mcp_app, settings.api_key.get_secret_value())
    routes = [Route("/health", health), Route("/metrics", metrics), Mount("/", protected)]
    return Starlette(routes=routes, lifespan=lifespan)


def production_app() -> Starlette:
    """Uvicorn starts this one."""
    configure_logging()
    configure_tracing()
    settings = Settings()
    http = httpx2.AsyncClient(timeout=10)
    pool = create_pool(settings.database_url.get_secret_value())
    if settings.cloudwatch_log_group:
        logs = CloudWatchLogs(boto3.client("logs"), settings.cloudwatch_log_group)
    else:
        logs = Loki(http, settings.loki_url)
    server = create_server(Prometheus(http, settings.prometheus_url), logs, PostgresShopDatabase(pool))
    return create_app(settings, server, [http, pool])
