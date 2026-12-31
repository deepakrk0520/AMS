# P10-T01 - MCP Architecture and Foundation

## Goal

Move the tools of the agents out of the AI backend, behind a standard interface.

## What is MCP?

The **Model Context Protocol** is a standard for connecting AI applications with tools and data. A *server* offers tools; a *client* lists and calls
them. It is often compared with USB: a tool is written once, and every application that speaks MCP can use it.

## Before and after

```
before:   AI backend ---------------------------> Prometheus, Loki

after:    AI backend --MCP--> MCP server ams-mcp --> Prometheus, Loki, database of the shop
          Claude Code, IDE, ... --^
```

## Is that worth it?

| Advantage | Here |
|---|---|
| **Separate rights** | The AI backend talks to a language model and reads texts from outside. It has no longer any access to monitoring or to the shop's database |
| Reuse | A developer can use the same tools in an own AI assistant |
| One place for limits, logs and metrics | Every call of a tool passes through the server |

The price is one more container and one more thing that can fail. For two simple tools and one client, plain functions would be the better choice.

## Decisions

- **One server with four subjects,** not four servers. They have the same users, rights and releases. Another system, such as GitHub in Phase 11,
  gets its own server.
- **Same Python project and image as the AI backend, but its own process.** The two packages do not import each other. In return, the tests can
  connect the real client with the real server.
- **Specification of 2026-07-28 and version 2 of the Python library.** Requests are stateless, so several copies of the server could run behind
  a load balancer.

| Folder in `ai/ams-agents` | Contains |
|---|---|
| `ams_mcp/` | The server |
| `ams_ai/adapters/mcp_tools.py` | The client |
| `ams_common/` | What both use: the log format |

Reasons in short: [ADR-010](../adr/ADR-010-mcp.md).
