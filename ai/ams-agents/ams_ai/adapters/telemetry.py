import re
from datetime import UTC, datetime
from typing import Any

import httpx2

from ams_ai.domain import TelemetryError

# Everything here ends up in a request to the language model, so its size is limited.
MAX_NAMES = 50
MAX_SERIES = 10
MAX_POINTS = 30
MAX_LINES = 30
MAX_LINE_LENGTH = 500


class PrometheusAndLoki:
    """Adapter for the port Telemetry."""

    def __init__(self, http: httpx2.AsyncClient, prometheus_url: str, loki_url: str) -> None:
        self.http = http
        self.prometheus_url = prometheus_url
        self.loki_url = loki_url

    async def metric_names(self, word: str) -> list[str]:
        names = await self.get(f"{self.prometheus_url}/api/v1/label/__name__/values")
        return [name for name in names if word.lower() in name.lower()][:MAX_NAMES]

    async def metric(self, promql: str, start: datetime, end: datetime) -> list[dict[str, Any]]:
        step = max(15, (end - start).total_seconds() / MAX_POINTS)
        data = await self.get(
            f"{self.prometheus_url}/api/v1/query_range",
            query=promql,
            start=start.timestamp(),
            end=end.timestamp(),
            step=step,
        )
        return [
            {"labels": series["metric"], "values": {clock(time): value for time, value in series["values"]}}
            for series in data["result"][:MAX_SERIES]
        ]

    async def containers(self) -> list[str]:
        return await self.get(f"{self.loki_url}/loki/api/v1/label/service/values")

    async def logs(self, container: str, text: str, start: datetime, end: datetime) -> list[str]:
        data = await self.get(
            f"{self.loki_url}/loki/api/v1/query_range",
            query=f"{{service={quote(container)}}} |~ {quote('(?i)' + re.escape(text))}",
            start=start.isoformat(),
            end=end.isoformat(),
            limit=MAX_LINES,
            direction="backward",
        )
        lines = [(int(time), line) for stream in data["result"] for time, line in stream["values"]]
        return [f"{clock(time / 1e9)} {line[:MAX_LINE_LENGTH]}" for time, line in sorted(lines)]

    async def get(self, url: str, **params: Any) -> Any:
        try:
            response = await self.http.get(url, params=params)
        except httpx2.HTTPError as error:
            raise TelemetryError("This system cannot be reached at the moment. Go on without it.") from error
        if response.is_client_error:
            raise TelemetryError(f"The query is wrong: {response.text[:300]}")
        if response.is_error:
            raise TelemetryError("This system has a problem at the moment. Go on without it.")
        return response.json()["data"]


def clock(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, UTC).strftime("%H:%M:%S")


def quote(text: str) -> str:
    """A LogQL string. Without this, a quotation mark in the text could change the query."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'
