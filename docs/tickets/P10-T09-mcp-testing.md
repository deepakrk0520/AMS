# P10-T09 - MCP Integration Testing

## Goal

Know that client, server and systems really work together, not only each one on its own.

| Level | What is real | What is simulated |
|---|---|---|
| `test_agents.py`, `test_workflow.py` | Agents, client and server in one process | OpenAI, Prometheus, Loki |
| `test_mcp.py` | Client and server over HTTP: key, host names, outages | Prometheus, Loki |
| `test_shop_database.py` | PostgreSQL, the shop's migrations, the user and its rights, a lock | Nothing |
| Full-system test | Everything in Docker, with real failures | Only OpenAI |

## Worth a look

- `test_an_unknown_tool_does_not_reach_the_model`: the allowlist works.
- `test_every_tool_only_reads`: nobody can add a writing tool by accident.
- `test_the_user_can_do_nothing_else`: the rights in the database, not only the code, prevent harm.

## Evaluation of the agents

`python -m evals.run` uses the real MCP server with recorded data. So the model sees exactly the names and descriptions that it sees in production. The case
`full-connection-pool` now also has recorded locks.

## Verify

```bash
cd ai/ams-agents
uv run pytest                                              # 81 tests, needs Docker
cd ../..
node --test tests/infrastructure/infrastructure.test.mjs   # about 8 minutes
```

## Known limits

- The real language model has not chosen among these tools yet, because that needs a key. Whether 13 tools are too many for it has to be seen in the evaluation.
