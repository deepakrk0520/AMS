"""A small API in front of Docker.

Whoever controls Docker controls the whole computer. So only this program gets access to it, and it knows only two
changes, only for the services on its own list. AMS cannot extend that list.
"""

import logging
import secrets
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from ams_executor.docker import Docker, State

log = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EXECUTOR_", hide_input_in_errors=True)

    key: str = Field(min_length=32)
    project: str
    # Name in AMS -> service in the Compose file
    targets: dict[str, str]
    max_cpus: float = 4


class Cpus(BaseModel):
    cpus: float = Field(ge=0.5)


def create_app(settings: Settings, http: httpx.Client) -> FastAPI:
    docker = Docker(http, settings.project)

    def verify_key(credentials: Annotated[HTTPAuthorizationCredentials, Security(HTTPBearer())]) -> None:
        if not secrets.compare_digest(credentials.credentials.encode(), settings.key.encode()):
            raise HTTPException(401, "Invalid key")

    def allowed(target: str) -> str:
        if target not in settings.targets:
            log.warning("Refused: %r is not on the list", target)
            raise HTTPException(403, "This target is not on the list")
        return settings.targets[target]

    Service = Annotated[str, Depends(allowed)]
    app = FastAPI(title="AMS executor", docs_url=None, openapi_url=None)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "UP"}

    @app.get("/targets/{target}", dependencies=[Depends(verify_key)])
    def state(service: Service) -> State:
        return docker.state(service)

    @app.post("/targets/{target}/restart", dependencies=[Depends(verify_key)], status_code=204)
    def restart(target: str, service: Service) -> None:
        log.info("Restarting %s", target)
        docker.restart(service)

    @app.post("/targets/{target}/cpus", dependencies=[Depends(verify_key)], status_code=204)
    def set_cpus(target: str, service: Service, data: Cpus) -> None:
        if data.cpus > settings.max_cpus:
            raise HTTPException(409, f"At most {settings.max_cpus} CPUs are allowed")
        log.info("%s gets %s CPUs", target, data.cpus)
        docker.set_cpus(service, data.cpus)

    return app


def production_app() -> FastAPI:
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    transport = httpx.HTTPTransport(uds="/var/run/docker.sock")
    # Longer than the 30 seconds that a program gets to stop.
    http = httpx.Client(transport=transport, base_url="http://docker/v1.44", timeout=60)
    return create_app(Settings(), http)
