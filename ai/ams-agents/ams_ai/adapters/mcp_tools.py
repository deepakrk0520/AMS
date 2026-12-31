import logging
from collections.abc import Awaitable, Callable, Collection
from datetime import timedelta
from typing import Any

import httpx2
from langchain_core.tools import BaseTool, StructuredTool
from mcp import Client, MCPError, Tool
from mcp.client.streamable_http import streamable_http_client

from ams_ai.agents.tools import Period
from ams_ai.domain import ToolProblem, ToolsUnavailable

log = logging.getLogger(__name__)

# The agents should see what was normal before the incident.
TIME_BEFORE = timedelta(minutes=30)
TIMEOUT_SECONDS = 20
# Everything ends up in a request to the language model. The server has limits as well, but we do not rely on it.
MAX_LENGTH = 20_000


def connect_to(url: str, http: httpx2.AsyncClient) -> Callable[[], Client]:
    # Without keep_open_on_network_error, an outage would look like a bug in the library.
    return lambda: Client(
        streamable_http_client(url, http_client=http, keep_open_on_network_error=True),
        read_timeout_seconds=TIMEOUT_SECONDS,
    )


class McpTools:
    """Turns the tools of an MCP server into tools of LangChain (Adapter).

    LangChain's own adapter does not support version 2 of the MCP library yet.
    """

    def __init__(self, connect: Callable[[], Client], allowed: Collection[str]) -> None:
        self.connect = connect
        self.allowed = allowed

    async def tools(self, period: Period) -> list[BaseTool]:
        """Only tools that we know. A new tool on the server does not reach the model without a decision here."""
        try:
            offered = (await self.ask(lambda client: client.list_tools())).tools
        except ToolProblem as error:
            raise ToolsUnavailable(str(error)) from error
        tools = [self.convert(tool, period) for tool in offered if tool.name in self.allowed]
        if missing := self.allowed - {tool.name for tool in tools}:
            log.warning("The MCP server does not offer all tools", extra={"missing": sorted(missing)})
        return tools

    def convert(self, tool: Tool, period: Period) -> BaseTool:
        """The arguments `start` and `end` are hidden from the model and filled in here, so it cannot get them wrong."""
        times = {"start": (period.start - TIME_BEFORE).isoformat(), "end": period.end.isoformat()}
        schema = tool.input_schema
        filled_in = times.keys() & schema["properties"].keys()
        visible = {
            "type": "object",
            "properties": {name: value for name, value in schema["properties"].items() if name not in filled_in},
            "required": [name for name in schema.get("required", []) if name not in filled_in],
        }

        async def call(**arguments: Any) -> str:
            return await self.call(tool.name, arguments | {name: times[name] for name in filled_in})

        return StructuredTool(name=tool.name, description=tool.description, args_schema=visible, coroutine=call)

    async def call(self, name: str, arguments: dict[str, Any]) -> str:
        result = await self.ask(lambda client: client.call_tool(name, arguments))
        text = "\n".join(part.text for part in result.content if part.type == "text")[:MAX_LENGTH]
        if result.is_error:
            raise ToolProblem(text)
        return text or "Nothing found"

    async def ask[T](self, question: Callable[[Client], Awaitable[T]]) -> T:
        """One short connection for each question. The protocol has no sessions any more, so this costs little."""
        problem = None
        try:
            async with self.connect() as client:
                return await question(client)
        except* MCPError as errors:  # the library puts errors into groups
            problem = errors
        log.warning("The MCP server does not answer", exc_info=problem)
        raise ToolProblem("The tools cannot be reached at the moment. Go on without them.") from problem
