from datetime import datetime

import httpx2

from ams_mcp.adapters.web import clock, get_data
from ams_mcp.ports import Rows

# Everything here ends up in a request to the language model, so its size is limited.
MAX_NAMES = 50
MAX_SERIES = 10
MAX_POINTS = 30


class Prometheus:
    """Adapter for the port Metrics."""

    def __init__(self, http: httpx2.AsyncClient, url: str) -> None:
        self.http = http
        self.url = f"{url}/api/v1"

    async def names(self, word: str) -> list[str]:
        names = await get_data(self.http, f"{self.url}/label/__name__/values")
        return [name for name in names if word.lower() in name.lower()][:MAX_NAMES]

    async def over_time(self, promql: str, start: datetime, end: datetime) -> Rows:
        data = await get_data(
            self.http,
            f"{self.url}/query_range",
            query=promql,
            start=start.timestamp(),
            end=end.timestamp(),
            step=max(15, (end - start).total_seconds() / MAX_POINTS),
        )
        return [
            {"labels": series["metric"], "values": {clock(time): value for time, value in series["values"]}}
            for series in data["result"][:MAX_SERIES]
        ]

    async def now(self, promql: str) -> Rows:
        data = await get_data(self.http, f"{self.url}/query", query=promql)
        return [{**series["metric"], "value": series["value"][1]} for series in data["result"][:MAX_NAMES]]
