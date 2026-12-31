# P10-T03 - MCP Server Foundation

## Goal

A server that is safe to run, before it gets its tools.

## How it works

| File in `ams_mcp/` | Task |
|---|---|
| `app.py` | Web application: key, health, metrics. Connects the parts |
| `server.py` | Creates the MCP server and records every call |
| `tools/` | What the model sees: names, arguments, descriptions |
| `ports.py` | What the tools need (Ports) |
| `adapters/` | Prometheus, Loki and PostgreSQL |

## Access

- **Key.** Every request needs `Authorization: Bearer <AMS_MCP_API_KEY>`. Only `/health` and `/metrics` are open.
- **Host names.** Requests for unknown host names are refused. Otherwise, a web page could reach the server through the browser of a developer
  (*DNS rebinding*).
- The port is open only on your own computer.

MCP describes OAuth for servers that people from outside use. One key is enough between two of our own services. OAuth becomes necessary as soon as
different users need different rights.

## To start it

Add `AMS_MCP_API_KEY` and `AMS_MCP_DB_PASSWORD` to `.env` (see `.env.example`), then:

```bash
docker compose --profile ams --profile ai up -d --build
```

## To use it in your own assistant

For example in Claude Code, with the key from `.env`:

```bash
claude mcp add --transport http shopsphere http://localhost:8002/mcp --header "Authorization: Bearer <key>"
```

The results of the tools are then sent to the provider of that assistant.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_mcp.py
```
