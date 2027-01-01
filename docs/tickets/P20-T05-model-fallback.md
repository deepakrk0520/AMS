# P20-T05 - A Second Model Stands In

## Goal

If the main model is away, or today's money is spent, another model goes on. Until now the investigation waited.

## Use it

```bash
# .env
AI_MODEL=gpt-6.2-sol
AI_FALLBACK_MODEL=ai/qwen3.5:9b
```

Empty means: no second model, as before. That is also the default, because the local model has to be downloaded first ([Running](../running.md)).

## How it works

```
Redact -> Fallback -+-> Metered -> DailyBudget -> CircuitBreaker -> OpenAiErrors -> TraceModel -> OpenAI
                    +-> Metered -> CircuitBreaker -> OpenAiErrors -> FormAfterTools -> TraceModel -> local model
```

`Fallback` (in `ams_ai/agents/middleware.py`) asks the first model. On `ModelUnavailable` it asks the next one.

| Problem of the main model | What happens |
|---|---|
| Timeout, rate limit, server error (after two retries of the library) | The second model answers |
| Three failures in a row | The circuit breaker opens. The main model is skipped at once, and tried again after a minute |
| The daily budget is spent | The free model goes on. It has no budget, because it costs nothing |
| A useless answer | **No** change of the model. The model can be reached, so this is not an outage |
| Both are away | The investigation waits and goes on later, as before |

**It changes in the middle of a conversation.** The second model gets everything that the first one has asked and found out.

**People are told.** The analysis in AMS carries the warning "The main model was not available, so ... has answered." A weaker model makes more mistakes, and whoever approves a repair has to know it.

## Why not LangChain's own class?

`ModelFallbackMiddleware` only exchanges the model. In this project each model has its own prices, its own circuit breaker, its own translation of errors, and the local one needs two steps for a form. With LangChain's class, the free answers would be counted with the prices of OpenAI, and one breaker would block both. So each model gets a complete way of its own (`Route`), and the fallback chooses between ways.

*Patterns:* Chain of Responsibility for the steps, and the same idea as the fallback of a circuit breaker in the shop.

## Verify

```bash
cd ai/ams-agents && uv run pytest tests/test_fallback.py
```

## Known limits

- The prompts were written for both models together. Nobody has measured how good an answer is that two models have made.
- If the main model is a local one and the second is OpenAI, data leaves the computer during an outage. Whoever sets it up that way has to want it.
- The vectors for the search have no second model. Vectors of two models cannot be compared.
- The evaluation never uses a second model. It would mix two results.
