# P12-T04 - LLM Output Validation

## Goal

An answer of the model is input from outside, like any other.

| Check | Question | If not |
|---|---|---|
| Form (Pydantic, since Phase 7) | Are all fields there, with the right types and lengths? | The step is repeated |
| References (since Phase 8) | Does finding number 7 exist? | It is left out |
| **Evidence** | Does a sure diagnosis name at least one existing finding? | Its confidence is lowered to 0.4, with a warning |
| **Links** | Does the text lead to a page outside of our systems? | The link is removed, with a warning |
| **Secrets** | Does it contain a password or personal data? | They are removed |
| **Dangerous steps** (in AMS) | Does a recommended step delete data, for example? | A warning, and a higher risk |

## Why links?

The answer also goes to the chat and to ServiceNow. "Log in at https://..." from an AI that people trust would be perfect phishing. Links inside our own network, such as
`http://api:8080`, stay.

## Why lower the confidence?

The confidence has consequences: it decides about another round of investigation and about the risk of actions. A model that is sure without evidence is guessing.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_guardrails.py
```

## Known limits

- We check that a finding exists, and not whether it really proves the cause. That would need a second model.
