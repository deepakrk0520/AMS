# P8-T01 - LangChain Integration

## Goal

Build agents with LangChain without losing the protection of Phase 7: circuit breaker, daily budget and metrics.

## What LangChain does here

| Part | Task |
|---|---|
| `ChatOpenAI` | The connection to OpenAI. Created in `adapters/openai_model.py` |
| `create_agent` | The agent loop: ask the model, run the tools it wants, ask again, until it answers |
| `ProviderStrategy` | The answer has a fixed form, checked by OpenAI and by us |
| `@tool` | Turns a Python function into a tool for the model |
| Middleware | Runs around each question to the model |

`AgentFactory` in `agents/agent.py` puts these parts together, the same way for each agent.

## From decorators to middleware

In Phase 7 our own classes wrapped our own model interface. An agent asks the model many times by itself, so
the protection has to sit inside the agent loop. LangChain's middleware is the place for it, and it follows the
same idea: each part wraps the next one.

```
PIIMiddleware -> limits -> Metered -> DailyBudget -> CircuitBreaker -> OpenAiErrors -> OpenAI
```

| Middleware | From | Task |
|---|---|---|
| `PIIMiddleware` | LangChain | Replaces email addresses before they are sent |
| `ToolCallLimitMiddleware`, `ModelCallLimitMiddleware` | LangChain | An agent cannot go on forever ([P8-T04](P8-T04-evidence-agent.md)) |
| `ToolErrorMiddleware` | LangChain | The agent can read what was wrong with its query |
| `Metered` | ours | Log line and metrics, now for each agent |
| `DailyBudget` | ours | One budget for all agents together |
| `CircuitBreaker` | ours | One breaker for all agents together |
| `OpenAiErrors` | ours | Translates foreign errors into ours |

## Decisions

- **LangChain's `BaseChatModel` replaces our port `LanguageModel`.** A second interface around it would only copy
  it. Another provider needs a change in one file, `adapters/openai_model.py`
  ([ADR-008](../adr/ADR-008-langgraph-workflow.md)).
- **OpenAI keeps nothing** (`store=False`). So that the model does not forget its thoughts between two tool calls,
  they travel back and forth in encrypted form.
- **LangSmith is not used.** LangChain sends data there only if somebody sets its environment variables.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_agents.py tests/test_middleware.py
```

## Known limits

- Built and tested with a simulated OpenAI. **A request with a real key has not been made yet.**
