"""The HTTP side of the service. It gets its parts from app.state, where app.py has put them."""

import logging
import secrets
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, Security, status
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from ams_ai.domain import (
    AlreadyRunning,
    AmsUnavailable,
    IncidentNotFound,
    MemoryUnavailable,
    ModelUnavailable,
    ToolsUnavailable,
    UnusableAnswer,
)
from ams_ai.investigator import Investigator
from ams_ai.metrics import SPENT

log = logging.getLogger(__name__)
router = APIRouter()


def verify_key(request: Request, key: Annotated[str, Security(APIKeyHeader(name="X-API-Key"))]) -> None:
    if not secrets.compare_digest(key.encode(), request.app.state.api_key.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")


@router.get("/api/v1/health")
def health(request: Request, response: Response) -> dict[str, str]:
    """Is the watcher alive? It does not call OpenAI, because that would cost money."""
    if request.app.state.watcher_task.done():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "DOWN"}
    return {"status": "UP"}


@router.get("/metrics", include_in_schema=False)
async def metrics(request: Request) -> Response:
    SPENT.set(await request.app.state.ledger.spent_today())  # stored, so a restart does not hide it
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@router.post("/api/v1/incidents/{id}/analyses", status_code=201, dependencies=[Depends(verify_key)])
async def investigate_now(request: Request, id: uuid.UUID) -> dict[str, Any]:
    """Investigates an incident at once, also if it has an analysis already. Takes a few minutes."""
    investigator: Investigator = request.app.state.investigator
    return await investigator.investigate(str(id))


@router.get("/api/v1/usage", dependencies=[Depends(verify_key)])
async def usage(request: Request) -> dict[str, Any]:
    """What the language model has cost in the last 30 days: per day, per agent, and the most expensive incidents."""
    return await request.app.state.ledger.report()


ERRORS = {
    IncidentNotFound: (status.HTTP_404_NOT_FOUND, "Incident not found"),
    AlreadyRunning: (status.HTTP_409_CONFLICT, "This incident is being investigated right now"),
    UnusableAnswer: (status.HTTP_502_BAD_GATEWAY, "The language model gave no usable answer"),
    ModelUnavailable: (status.HTTP_503_SERVICE_UNAVAILABLE, "The language model is not available, try again later"),
    MemoryUnavailable: (status.HTTP_503_SERVICE_UNAVAILABLE, "The database is not available, try again later"),
    ToolsUnavailable: (status.HTTP_503_SERVICE_UNAVAILABLE, "The MCP server is not available, try again later"),
    AmsUnavailable: (status.HTTP_503_SERVICE_UNAVAILABLE, "The AMS API is not available, try again later"),
}


def add_error_handlers(app: FastAPI) -> None:
    """The caller gets a general sentence, the log gets the details."""

    def handle(request: Request, error: Exception) -> JSONResponse:
        status_code, message = ERRORS[type(error)]
        log.warning("%s: %s", type(error).__name__, error, extra={"path": request.url.path})
        return JSONResponse({"detail": message}, status_code)

    for error_type in ERRORS:
        app.add_exception_handler(error_type, handle)
