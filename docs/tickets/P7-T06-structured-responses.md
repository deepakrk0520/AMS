# P7-T06 - Structured LLM Responses

## Goal

Get an answer that a program can use, not just text.

## How it works

The wanted answer is a class in `domain.py`:

```python
class Analysis(BaseModel):
    summary: Text
    evidence: list[Text] = Field(max_length=10)
    possible_causes: list[PossibleCause] = Field(min_length=1, max_length=5)
    next_steps: list[Text] = Field(min_length=1, max_length=10)
```

The OpenAI library turns it into a JSON schema and sends it along. OpenAI makes the model stick to this
form. The library then checks the answer and returns an `Analysis` object. The AMS API checks it once
more when it is stored.

Three cases have no usable answer. Each leads to `UnusableAnswer`, and nothing is stored:

| Case | Reason |
|---|---|
| Cut off | The answer reached the token limit |
| Refused | The model did not want to answer |
| Wrong form | Should not happen, but is checked |

## Decisions

- **The same structure as in `ai-ams-architecture.md`,** which the AMS API and pages already use.
- **Limits for the lengths,** so the page stays readable.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_openai_model.py
```

## Known limits

- The right form does not mean the right content. The confidence is the model's own guess, not a
  measured probability.

## Later changes

Phase 8 replaced the single question by three agents. Each has its own form of answer, all in `domain.py`.
