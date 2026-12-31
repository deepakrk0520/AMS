# P7-T03 - OpenAI API Integration

## Goal

Ask a language model, in one place, safely.

## How it works

`OpenAiModel` in `adapters/openai_model.py` has one function, `ask`. It uses the official OpenAI library
and the Responses API:

```python
answer = await model.ask(PROMPT, data, Analysis)
```

It takes the instructions, the data, and the wanted type of the answer (P7-T06).

Around it lie three wrappers. Each has the same function `ask`, so the rest of the code does not notice
them:

```
Metered( DailyBudget( CircuitBreaker( OpenAiModel ) ) )
```

| Layer | Task |
|---|---|
| `Metered` | Log line and metrics: result, tokens, cost, duration |
| `DailyBudget` | Refuses questions once `AI_DAILY_BUDGET_USD` is spent (P7-T04) |
| `CircuitBreaker` | After three failures in a row, asks no more for 60 seconds |
| `OpenAiModel` | The request. The library tries again twice after a timeout, a rate limit or a server error |

## Design patterns

| Pattern | Problem it solves | Alternative and trade-off |
|---|---|---|
| Adapter | OpenAI's requests and errors stay in one file | Calling the library directly is shorter, but ties everything to one provider |
| Decorator | Breaker, budget and metrics are separate, testable and can be combined | One big class is less code, but mixes four tasks. With wrappers the **order matters**: metrics are outside, so refused questions are counted too |
| Circuit Breaker | An outage does not lead to endless slow requests | A library such as `pybreaker` can do more; 40 lines of our own are easier to read and explain |
| Retry with backoff | Short disturbances are not noticed | It is inside the breaker, so three tries count as one failure |

## Which data leaves your computer

| Sent to OpenAI | Not sent |
|---|---|
| Service name, description and status | Service owner and health URL |
| Title, description, alerts of the incident | Names and email addresses of AMS users |
| Timeline with comments | Passwords, tokens, customer data from the shop |
| Up to five earlier incidents with their analyses | Logs, metrics and traces |

The list is made in the function `describe` in `analyzer.py`. **Comments and descriptions are sent as
they are.** Whoever writes a name or a secret into a comment sends it along. Removing such text
automatically is part of Phase 12.

According to [OpenAI's documentation](https://developers.openai.com/api/docs/guides/your-data), data
from the API is not used for training by default. We send `store=False`, so OpenAI does not keep the
answer for later requests; its abuse monitoring may keep data for up to 30 days.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_openai_model.py tests/test_decorators.py
```

## Known limits

- Built and tested with a simulated OpenAI. A request with a real key has not been made yet.

## Later changes

Phase 8 replaced the single question by three agents. `OpenAiModel` became LangChain's `ChatOpenAI`, and the wrappers
became middleware ([P8-T01](P8-T01-langchain-integration.md)). **Logs and metrics are now sent to OpenAI, too**
([P8-T04](P8-T04-evidence-agent.md)). The list of data from AMS is made in `choose_facts` in `workflow.py`.

Since Phase 12, passwords, tokens and many kinds of personal data are removed before anything is sent ([P12-T08](P12-T08-redaction.md)). Names in ordinary sentences are still sent.
