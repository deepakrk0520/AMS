from typing import Any

import httpx

from ams.config import settings


class Refused(Exception):
    """The executor will not do it. Nothing has changed."""


class NoAnswer(Exception):
    """We do not know whether something has changed."""


class Executor:
    """Client for ams_executor."""

    def __init__(self, http: httpx.Client) -> None:
        self.http = http

    def state(self, target: str) -> dict[str, Any]:
        return self.call("GET", target).json()

    def restart(self, target: str) -> None:
        self.call("POST", f"{target}/restart")

    def set_cpus(self, target: str, cpus: float) -> None:
        self.call("POST", f"{target}/cpus", json={"cpus": cpus})

    def call(self, method: str, path: str, **options: Any) -> httpx.Response:
        try:
            response = self.http.request(method, f"/targets/{path}", **options)
        except httpx.HTTPError as error:
            raise NoAnswer(type(error).__name__) from error
        if response.is_client_error:
            raise Refused(f"The executor refuses: {response.json()['detail']}")
        if not response.is_success:
            raise NoAnswer(f"HTTP {response.status_code}")
        return response


executor = Executor(
    httpx.Client(
        base_url=settings.executor_url,
        headers={"Authorization": f"Bearer {settings.executor_key}"},
        timeout=70,
    )
)
