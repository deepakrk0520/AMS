# P8-T08 - Agent State and Memory Management

## Goal

Do not lose, and do not pay twice, what the agents have already found out.

## Two kinds of memory

| | Short-term | Long-term |
|---|---|---|
| Contains | The state of a running investigation | Earlier incidents, their analyses, and the decisions of people |
| Where | PostgreSQL `ams-ai-postgres` | AMS |
| Until | The result is stored in AMS | Permanently |

## Short-term: checkpoints

LangGraph saves the state after each step, under the id of the incident. If the service is stopped in the middle, the
next round finds the saved state and goes on:

```python
unfinished = (await self.graph.aget_state(config)).next
start = None if unfinished else {"incident_id": incident_id}   # None means: go on
```

This was tried with a real stop: the service was killed during planning. After the restart it asked only the planning
agent again, and stored one result.

- LangGraph saves while the next step already runs. A crash repeats one step at most.
- After the result is stored, or after three failed attempts, the saved state is deleted. It contains log lines.
- Only our own classes can be loaded from the database (`serializer` in `adapters/memory.py`). Otherwise, somebody
  who can write to the database could start foreign code.

## Long-term: AMS

There is no second collection of "memories". AMS already knows earlier incidents, analyses and decisions, and people can
see and correct them there. Searching in documents and older incidents by meaning is Phase 9.

## Decisions

- **An own database, not the one of AMS.** The AI backend keeps only one door into AMS, its API.
- **PostgreSQL and not SQLite or Redis.** The project knows it already, and Phase 9 can use it for vectors.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```

## Known limits

- The daily budget and the number of attempts are not saved. A restart sets them back to zero.
- If a person closes an incident while its investigation is paused, the saved state stays in the database.
- After a long pause, the investigation goes on with the older evidence.

## Later changes

Searching earlier incidents by meaning came with Phase 9 ([P9-T01](P9-T01-knowledge-base.md)). The database uses an image with
pgvector and a new volume.
