"""The few requests to the Docker Engine that we need."""

import json
from typing import Any

import httpx
from pydantic import BaseModel

NANO = 1_000_000_000


class State(BaseModel):
    running: bool
    # Without a health check in the Compose file, "running" is all we know.
    healthy: bool
    started_at: str
    cpus: float  # 0 means no limit


class Docker:
    def __init__(self, http: httpx.Client, project: str) -> None:
        self.http = http
        self.project = project

    def find(self, service: str) -> str:
        """The container of a Compose service. Looks only in our own project, so other containers are out of reach."""
        labels = [f"com.docker.compose.project={self.project}", f"com.docker.compose.service={service}"]
        params = {"all": "true", "filters": json.dumps({"label": labels})}
        [container] = self.call("GET", "/containers/json", params=params).json()
        return container["Id"]

    def state(self, service: str) -> State:
        found = self.call("GET", f"/containers/{self.find(service)}/json").json()
        state = found["State"]
        return State(
            running=state["Running"],
            healthy=state["Running"] and state.get("Health", {}).get("Status", "healthy") == "healthy",
            started_at=state["StartedAt"],
            cpus=found["HostConfig"]["NanoCpus"] / NANO,
        )

    def restart(self, service: str) -> None:
        """Asks the program to stop, and ends it after 30 seconds if it does not."""
        self.call("POST", f"/containers/{self.find(service)}/restart", params={"t": 30})

    def set_cpus(self, service: str, cpus: float) -> None:
        self.call("POST", f"/containers/{self.find(service)}/update", json={"NanoCpus": round(cpus * NANO)})

    def call(self, method: str, path: str, **options: Any) -> httpx.Response:
        return self.http.request(method, path, **options).raise_for_status()
