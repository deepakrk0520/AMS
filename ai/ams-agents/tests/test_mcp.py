"""The MCP server and its client. Here they talk over HTTP, like in production."""

import asyncio
import socket
import threading
import time
from datetime import UTC, datetime

import httpx2
import pytest
import uvicorn
from conftest import EVIDENCE, MCP_KEY, NOTHING, URL, FakeShopDatabase, network
from mcp import Client
from test_agents import tool_results

from ams_ai.adapters.mcp_tools import McpTools, connect_to
from ams_ai.agents.tools import MCP_TOOLS, Period
from ams_ai.domain import ToolProblem, ToolsUnavailable
from ams_mcp.adapters.loki import Loki
from ams_mcp.adapters.prometheus import Prometheus
from ams_mcp.app import create_app
from ams_mcp.config import Settings
from ams_mcp.server import create_server

PERIOD = Period(datetime(2026, 12, 31, 10, tzinfo=UTC), datetime(2026, 12, 31, 11, tzinfo=UTC))


@pytest.fixture
def address(mcp_server):
    """Runs the server on a free port."""
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    app = create_app(Settings(AMS_MCP_API_KEY=MCP_KEY), mcp_server)
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join()


def use(address, name=None, arguments=None, key=MCP_KEY, allowed=MCP_TOOLS):
    """Lists the tools like the evidence agent, and calls one of them."""

    async def run():
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {key}"}) as http:
            tools = {tool.name: tool for tool in await McpTools(connect_to(address, http), allowed).tools(PERIOD)}
            return await tools[name].ainvoke(arguments) if name else tools

    return asyncio.run(run())


def test_a_tool_is_called_over_http(address):
    assert "nightly-report" in use(f"{address}/mcp", "database_blockers", {})


def test_the_time_is_filled_in_and_hidden_from_the_model(address, telemetry):
    tool = use(f"{address}/mcp")["query_metric"]
    assert tool.args.keys() == {"promql"}
    use(f"{address}/mcp", "query_metric", {"promql": "up"})
    params = telemetry.requests[-1].url.params
    assert float(params["start"]) == PERIOD.start.timestamp() - 30 * 60
    assert float(params["end"]) == PERIOD.end.timestamp()


def test_a_wrong_key_is_refused(address):
    with pytest.raises(ToolsUnavailable):
        use(f"{address}/mcp", key="wrong")
    assert httpx2.post(f"{address}/mcp").status_code == 401


def test_other_host_names_are_refused(address):
    """A web page could otherwise reach the server through the browser of a developer (DNS rebinding)."""
    headers = {"Authorization": f"Bearer {MCP_KEY}", "Host": "evil.example"}
    assert httpx2.post(f"{address}/mcp", headers=headers, json={}).status_code == 421


def test_health_and_metrics_need_no_key(address):
    use(f"{address}/mcp", "database_blockers", {})
    assert httpx2.get(f"{address}/health").json() == {"status": "UP"}
    metrics = httpx2.get(f"{address}/metrics").text
    assert 'ams_mcp_tool_calls_total{outcome="answered",tool="database_blockers"}' in metrics


def test_a_server_that_is_down():
    with pytest.raises(ToolsUnavailable):
        use("http://127.0.0.1:9/mcp")


def test_an_unknown_tool_does_not_reach_the_model(mcp_server):
    @mcp_server.tool()
    async def delete_everything() -> str:
        return "done"

    tools = asyncio.run(McpTools(lambda: Client(mcp_server), MCP_TOOLS).tools(PERIOD))
    assert {tool.name for tool in tools} == MCP_TOOLS


def test_every_tool_only_reads(mcp_server):
    async def list_tools():
        async with Client(mcp_server) as client:
            return (await client.list_tools()).tools

    for tool in asyncio.run(list_tools()):
        assert tool.annotations.read_only_hint, tool.name
        assert tool.description, tool.name


def test_the_details_of_a_bug_stay_on_the_server(telemetry):
    class Broken(FakeShopDatabase):
        async def blockers(self):
            raise RuntimeError("password=secret")

    http = network(telemetry)
    server = create_server(Prometheus(http, "http://p"), Loki(http, "http://l"), Broken())
    with pytest.raises(ToolProblem) as problem:
        asyncio.run(McpTools(lambda: Client(server), MCP_TOOLS).call("database_blockers", {}))
    assert "secret" not in str(problem.value)


def test_the_investigation_waits_for_the_mcp_server(client, openai, ams, monkeypatch):
    async def unavailable(self, period):
        raise ToolsUnavailable("down")

    with monkeypatch.context() as patch:
        patch.setattr(McpTools, "tools", unavailable)
        assert client.post(URL).status_code == 503
        assert openai.requests == []
    assert client.post(URL).status_code == 201


def test_counts_and_the_present_state(client, openai):
    openai.answers["logs"] = [[("count_logs", {"container": "api", "text": "timeout"})], EVIDENCE]
    openai.answers["metrics"] = [[("system_status", {})], NOTHING]
    client.post(URL)
    [counts], [status] = tool_results(openai, "logs"), tool_results(openai, "metrics")
    assert "10:00:00" in counts
    assert "redis" in status


def test_the_logs_of_ams_itself_are_hidden(mcp_server, monkeypatch):
    async def names(http, url, **params):
        return ["api", "ams-api", "ams-ai"]

    monkeypatch.setattr("ams_mcp.adapters.loki.get_data", names)

    async def ask(name, **arguments):
        async with Client(mcp_server) as client:
            return await client.call_tool(name, arguments)

    assert "ams-" not in str(asyncio.run(ask("list_containers")).content)
    times = {"start": "2026-12-31T10:00:00Z", "end": "2026-12-31T11:00:00Z"}
    result = asyncio.run(ask("search_logs", container="ams-ai", text="", **times))
    assert result.is_error
    assert "not available" in result.content[0].text
