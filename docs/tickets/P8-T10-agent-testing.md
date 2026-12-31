# P8-T10 - Agent Workflow Testing

## Goal

Test everything around the model without a key, without cost, and with the same result each time.

## How it works

OpenAI, AMS, Prometheus and Loki are replaced at the network level (`tests/conftest.py`). LangChain, LangGraph and all of
our code are real. The simulated OpenAI plays all agents; it recognises them by the wanted form of the answer:

```python
openai.answers["Plan"] = [500, PLAN]   # first an error, then a good answer
```

| File | Tests |
|---|---|
| `test_workflow.py` | The way through the graph, the second round, continuing after a restart |
| `test_agents.py` | What is sent, the tools, the limits, unusable answers |
| `test_middleware.py` | Circuit breaker and budget |
| `test_api.py`, `test_watcher.py` | The HTTP side and the automatic start |
| `test_evals.py` | The graders: a good candidate passes, a bad one fails |

The infrastructure test (P4-T08) runs the agents in containers, with the real Prometheus, Loki and PostgreSQL. It
causes failures in the shop and checks that both incidents get an analysis with real metrics and logs, and an action that waits
for approval.

## Run

```bash
cd ai/ams-agents
uv run pytest
uv run ruff check .
```

Result when delivered: 44 tests pass, and 62 in `ai/ams-api`.

## Known limits

- These tests say nothing about the quality of the answers. See [P8-T09](P8-T09-agent-evaluation.md).

## Later changes

Since Phase 9 there are 61 tests. Those of the knowledge base start a PostgreSQL with pgvector, so Docker has to run.

Since Phase 10 there are 81 tests, among them those of the MCP server ([P10-T09](P10-T09-mcp-testing.md)).
