# P8-T05 - Incident Diagnosis Agent

## Goal

Find the most likely cause, and be honest about how sure that is.

## Answer

| Field | Meaning |
|---|---|
| `summary` | One sentence |
| `possible_causes` | Up to five, each with a confidence from 0 to 1 |
| `supporting_findings` | **Numbers** of the findings that support the first cause |
| `open_questions` | What the evidence agent should look up next |

## Why numbers?

A language model can invent facts that sound right. Here, the findings are numbered, and the agent can only point to
them. The text of the evidence in AMS therefore comes from the evidence agent, with its source, and not from the memory
of the diagnosis agent. A number that does not exist is left out.

## Why no tools?

An agent that searches and judges at the same time tends to look for what fits its first idea. The diagnosis agent
sees only facts. If something is missing, it has to ask, which makes its doubt visible.

The prompt asks it to separate cause and consequence, and to look for evidence against its own idea. It is in
`prompts/diagnose_incident_v1.md`.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```

## Known limits

- The confidence is an estimate of the model and not a measured probability.
