# ADR-010: Tools of the Agents behind an MCP Server

## Status

Accepted

## Context

The agents need more and more tools: logs, metrics, and now the database of the shop. The AI backend reads texts from outside and talks to a language model.
The more rights it has, the more damage a successful prompt injection can do. Developers would also like to use these tools in their own assistants.

## Decision

- A separate process, `ams-mcp`, offers the tools over the Model Context Protocol. Only this process has access to monitoring and to the shop's database.
- All tools only read. The database user can read three views and the statistics.
- The tools ask fixed questions. There is no tool for free SQL.
- The client uses only tools from its own list.
- We use version 2 of the official Python library and a small adapter of our own for LangChain.

## Reasons

- The rights are where no language model is involved.
- MCP is an open standard with clients in many applications.
- The ready-made adapter of LangChain needs the old version of the library.

## Consequences

- One more process. Without it, new investigations wait.
- A new kind of question needs a new tool, a release, and an entry in the list. That is slower, but intended.
- Tools that change something (Phase 13) must not simply be added here. They need approval and other rights.

More: [Design patterns](../architecture/design-patterns.md), [P10-T01](../tickets/P10-T01-mcp-architecture.md)
