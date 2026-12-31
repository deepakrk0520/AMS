# P8-T07 - Multi-Agent Orchestration

## Goal

Let three agents work together, in a way that people can predict and explain.

## Who is the boss?

The graph, which is ordinary Python code. No agent knows the others. They exchange only the shared state.

| Way to organise agents | Advantage | Why not here |
|---|---|---|
| **Fixed graph (chosen)** | Predictable, testable, no extra cost | |
| Supervisor: a model decides who works next | Fits tasks whose steps are unknown | An investigation always has the same steps. Each decision would cost a question and could be wrong |
| Handoff: agents pass the work to each other | Good for conversations | Nobody sees the whole way, and loops are possible |
| One agent for everything | Least code | One long prompt with three tasks, and an agent that judges its own search |

## Design patterns

| Pattern | Where |
|---|---|
| Orchestrator, Pipeline | `workflow.py` |
| Shared state (Blackboard) | `Investigation` |
| Feedback loop with a limit | `next_after_diagnosis` |
| Factory | `AgentFactory` |
| Chain of Responsibility | `agents/middleware.py` |

## Least privilege

Each agent gets only what it needs:

| Agent | Reads metrics and logs | Can propose actions |
|---|---|---|
| Evidence | yes | no |
| Diagnosis | no | no |
| Planning | no | yes, a person decides |

The agent that reads foreign text from logs cannot propose anything. An attack in a log line would have to survive the
findings and the diagnosis before it reaches an agent with any effect, and then a person still decides. This makes an attack
harder, not impossible.

## Errors

| Situation | What happens |
|---|---|
| OpenAI, AMS or the database is not available | The investigation pauses, and the next round goes on at the same step |
| An unusable answer | Up to three attempts, repeating only the failed step |
| The same incident is requested twice at once | The second request gets a 409 |

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py tests/test_watcher.py
```

## Known limits

- One incident after the other, and only one `ams-ai`. A second one would work on the same incidents.

## Later changes

Phase 12 added checks around all agents ([P12-T01](P12-T01-guardrails-architecture.md)).
