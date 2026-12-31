# P10-T02 - Python MCP Client

## Goal

Let the evidence agent use the tools of the MCP server as if they were its own.

## How it works

`McpTools` in `adapters/mcp_tools.py` does this for each investigation:

1. Ask the server which tools it offers.
2. Keep only those on our list.
3. Turn each one into a tool of LangChain (**Adapter**).

## Three details that matter

**An allowlist.** `MCP_TOOLS` names the tools that the agent may use. If someone adds a tool to the server, it does not reach the model by itself.

**The time is filled in.** Many tools need `start` and `end`. The client removes them from the description that the model sees, and fills in the time
of the incident. So the model cannot get it wrong, and saves tokens.

**One short connection for each call.** The protocol has no sessions any more, so a connection does not have to stay open. Errors are easier to handle
this way.

## Why no ready-made adapter?

LangChain has the package `langchain-mcp-adapters`. On 2026-12-31 it still needs version 1 of the MCP library. Our adapter has about 90 lines. When the package
supports version 2, it can replace ours without changes to the agents.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_mcp.py
```
