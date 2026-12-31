from fastapi import APIRouter, FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ams.actions.router import router as actions_router
from ams.ai.router import router as ai_router
from ams.audit.router import router as audit_router
from ams.database import SessionDep
from ams.errors import Conflict, Forbidden, NotFound
from ams.incidents.router import monitoring_router, webhook_router
from ams.incidents.router import router as incidents_router
from ams.integrations.router import router as integrations_router
from ams.notifications.router import router as notifications_router
from ams.observability import add_observability
from ams.redis_client import redis
from ams.remediation.router import router as remediation_router
from ams.services.router import router as services_router
from ams.users.router import router as users_router

app = FastAPI(title="AI AMS", version="0.1.0", description="Watches services and manages their incidents.")
add_observability(app)


@app.exception_handler(NotFound)
def not_found(request: Request, error: NotFound) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_404_NOT_FOUND)


@app.exception_handler(Conflict)
def conflict(request: Request, error: Conflict) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.exception_handler(Forbidden)
def forbidden(request: Request, error: Forbidden) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status.HTTP_403_FORBIDDEN)


api = APIRouter(prefix="/api/v1")
for router in (
    users_router,
    incidents_router,
    webhook_router,
    monitoring_router,
    integrations_router,
    remediation_router,
    services_router,
    actions_router,
    ai_router,
    notifications_router,
    audit_router,
):
    api.include_router(router)


@api.get("/health", tags=["Health"])
def health(session: SessionDep) -> dict[str, str]:
    """Fails with 500 when PostgreSQL or Redis cannot be reached."""
    session.execute(text("SELECT 1"))
    redis.ping()
    return {"status": "UP"}


app.include_router(api)
