import asyncio
import re
from datetime import datetime
from typing import Any

from botocore.client import BaseClient
from botocore.exceptions import BotoCoreError, ClientError
from mcp.server.mcpserver.exceptions import ToolError

MAX_LINES = 30
MAX_LINE_LENGTH = 500
MAX_POINTS = 20
TIMEOUT_SECONDS = 20
# As in the adapter for Loki: the agents must not read what other agents have written.
HIDDEN = ("ams-", "prometheus", "alertmanager", "database-setup")


class CloudWatchLogs:
    """Adapter for the port Logs on AWS (P14-T10). Asks with CloudWatch Logs Insights."""

    def __init__(self, client: BaseClient, prefix: str) -> None:
        self.client = client
        self.prefix = prefix  # of the log groups, for example /shopsphere/

    async def containers(self) -> list[str]:
        found = await self.ask(self.client.describe_log_groups, logGroupNamePrefix=self.prefix)
        names = [group["logGroupName"].removeprefix(self.prefix) for group in found["logGroups"]]
        return [name for name in names if not name.startswith(HIDDEN)]

    async def search(self, container: str, text: str, start: datetime, end: datetime) -> list[str]:
        query = f"fields @timestamp, @message | {contains(text)} | sort @timestamp desc | limit {MAX_LINES}"
        rows = await self.run(container, query, start, end)
        return [f"{time_of(row['@timestamp'])} {row['@message'][:MAX_LINE_LENGTH]}" for row in reversed(rows)]

    async def count(self, container: str, text: str, start: datetime, end: datetime) -> dict[str, str]:
        step = max(60, int((end - start).total_seconds() / MAX_POINTS))
        query = f"{contains(text)} | stats count(*) as lines by bin({step}s) as time | sort time asc"
        return {time_of(row["time"]): row["lines"] for row in await self.run(container, query, start, end)}

    async def run(self, container: str, query: str, start: datetime, end: datetime) -> list[dict[str, str]]:
        if container.startswith(HIDDEN):
            raise ToolError("These logs are not available")
        started = await self.ask(
            self.client.start_query,
            logGroupName=self.prefix + container,
            queryString=query,
            startTime=int(start.timestamp()),
            endTime=int(end.timestamp()),
        )
        for _ in range(TIMEOUT_SECONDS):
            answer = await self.ask(self.client.get_query_results, queryId=started["queryId"])
            if answer["status"] == "Complete":
                return [{field["field"]: field["value"] for field in row} for row in answer["results"]]
            await asyncio.sleep(1)
        raise ToolError("The search takes too long. Try a shorter time or go on without it.")

    async def ask(self, method: Any, **params: Any) -> dict[str, Any]:
        """The library of AWS waits for the network, so it runs in a thread of its own."""
        try:
            return await asyncio.to_thread(method, **params)
        except (BotoCoreError, ClientError) as error:
            raise ToolError("This system has a problem at the moment. Go on without it.") from error


def contains(text: str) -> str:
    """A regular expression between slashes. Without the escaping, a slash in the text could change the query."""
    pattern = re.escape(" ".join(text.split())).replace("/", r"\/")
    return f"filter @message like /(?i){pattern}/"


def time_of(timestamp: str) -> str:
    """2026-12-31 10:02:00.000 becomes 10:02:00."""
    return timestamp[11:19]
