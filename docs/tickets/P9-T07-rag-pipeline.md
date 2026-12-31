# P9-T07 - RAG Pipeline

## Goal

Bring the right knowledge to the right agent at the right time.

## The workflow, with two new steps

```
load -> recall -> collect_evidence -> diagnose -> recall_solutions -> plan -> report
                        ^                |
                        +--- not sure ---+
```

| Step | Searches with | Why |
|---|---|---|
| `recall` | The symptoms: title and alerts | The runbook tells the evidence agent where to look |
| `recall_solutions` | The cause that was found | Cause and symptom can be far apart: "slow shop" and "a report holds a lock" |
| Tool `search_knowledge` | What the evidence agent asks | For questions that come up on the way |

## Fixed steps or a tool?

| | Fixed step | Tool (agentic RAG) |
|---|---|---|
| Searches | always | when the model thinks of it |
| Cost | less than a cent | one more question to the model |
| Good for | what is always needed | what nobody can foresee |

We use both, each for what it is good at.

## Safety

Knowledge is data, too. A comment in an old incident could contain an instruction for the model. The prompts say not to follow it, the agents that read
it can at most propose, and a person decides ([P8-T07](P8-T07-orchestration.md)).

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_workflow.py
```
