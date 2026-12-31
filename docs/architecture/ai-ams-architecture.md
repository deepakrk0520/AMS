# AI AMS Architecture

How the AI part works, on one page. The big picture is in [System architecture](system-architecture.md).

## The three agents

```mermaid
flowchart LR
  load --> recall --> evidence[collect evidence<br/>agent with tools] --> diagnose[diagnose<br/>agent]
  diagnose -- not sure, once --> evidence
  diagnose --> solutions[recall solutions] --> plan[plan<br/>agent] --> report
```

| Agent | Sees | May |
|---|---|---|
| Evidence | The incident, the tools | Ask the tools. All of them only read |
| Diagnosis | The incident, the numbered findings, runbooks | Name causes with a confidence |
| Planning | The diagnosis, runbooks, the catalog of repairs | Propose. Nothing else |

The order is written in Python (LangGraph). No model decides who comes next. So each investigation ends, costs a limited amount, and can be tested.

**Why three and not one?** The agent that reads the texts of strangers cannot propose anything. The one that proposes never sees the raw logs.

## Around the agents

| Part | Job | Ticket |
|---|---|---|
| Knowledge base (RAG) | Runbooks and finished incidents, found by words and by meaning | [P9-T07](../tickets/P9-T07-rag-pipeline.md) |
| MCP server | 12 tools for metrics, logs and the state of the database | [P10-T01](../tickets/P10-T01-mcp-architecture.md) |
| Guardrails | Cleaning the input, checking the output | [P12-T01](../tickets/P12-T01-guardrails-architecture.md) |
| Checkpoints | A restart goes on where it stopped, and does not pay twice | [P8-T08](../tickets/P8-T08-state-and-memory.md) |
| Budget and ledger | A limit per day, costs per incident | [P15-T09](../tickets/P15-T09-cost-monitoring.md) |
| Evaluation | Incidents with known causes, and examiners | [P15-T06](../tickets/P15-T06-ai-response-quality.md) |

## From a proposal to a repair

```mermaid
flowchart LR
  proposal[Proposal of the AI] --> rules{Rules of AMS}
  rules -- forbidden --> blocked[Blocked]
  rules --> risk[Risk by AMS,<br/>not by the AI] --> person{Person}
  person -- rejects --> end1[Nothing happens.<br/>The agents see the reason next time]
  person -- approves --> known{In the catalog?}
  known -- no --> manual[A person does it]
  known -- yes --> run[Executor repairs] --> check{Alerts ended?}
  check -- yes --> done[Incident closed]
  check -- no --> back[Taken back]
```

Nothing runs without a person, not even at a low risk. That was planned differently at first (low risk runs by itself). [Phase 17](../tickets/P17-T08-root-cause-accuracy.md) has measured a real model: it is wrong too often to work alone.

## Layers in the code of `ams-ai`

```
ams_ai/domain.py          words and ports. Knows no library
ams_ai/workflow.py        the graph. Knows only the ports
ams_ai/agents, guardrails the agents and their rules
ams_ai/adapters           OpenAI or a local model, AMS, MCP, PostgreSQL
ams_ai/app.py             connects everything (Composition Root)
```

So the whole workflow runs in a test within milliseconds, with a simulated model and without a network. The reasons are in [ADR-007](../adr/ADR-007-ports-and-adapters-ai.md).

## How good is it?

The free model `qwen3.5:9b` was measured with 13 invented incidents: [the results](../tickets/P17-T08-root-cause-accuracy.md).

**Not proven:** how good OpenAI's models are here, and how the agents do with real incidents. The tests and the normal demo use a simulated model with prepared answers. They prove that the system around the model works, and nothing about diagnoses.
