# P17-T01 - Evaluation Framework and Architecture

## Goal

Know how good the agents are, find out why they fail, and notice when a change makes them worse. All of it free of charge.

## Three kinds of checks

| | Question | Model | When | Where |
|---|---|---|---|---|
| Tests | Does our code work? | simulated | every build | `tests/` |
| Free measurements | How good are guardrails, search by words and risk rules? | none | every build | `evals/security.py`, `evals/retrieval.py`, `ams-api/tests/test_risk_evaluation.py` |
| Evaluation of the agents | Are the answers right? | **real** | before a change of prompt, tool or model | `evals/run.py` |

## How an evaluation works

```mermaid
flowchart LR
  cases[18 cases with known causes] --> agents[The real agents and the real MCP server]
  model[qwen3.5 on this computer] --- agents
  agents --> recording[Recording: answers, tool calls, tokens, time]
  recording --> code[Examiners written in code]
  recording --> judge[Examiner that is a model]
  code --> result[results/latest.json]
  judge --> result
  result --> report[Report, goals, comparison with the baseline]
```

Only the data is recorded. Workflow, prompts, tools and guardrails are the same as in operation, so the evaluation measures the real thing.

| File in `ai/ams-agents/evals` | Task |
|---|---|
| `cases.py`, `cases/` | The incidents ([P17-T02](P17-T02-golden-dataset.md)) |
| `recording.py` | Writes down each tool call (*Decorator* around the toolbox) |
| `graders.py` | The examiners |
| `judge.py`, `judgements.json` | The examiner that is a model, and its own exam ([P17-T05](P17-T05-faithfulness-relevance.md)) |
| `run.py` | Solves the cases and saves the result |
| `report.py` | Summary, goals, regressions, page ([P17-T13](P17-T13-regression-suite.md), [P17-T16](P17-T16-reports-dashboard.md)) |

## The usual names of our grades

| Here | Usually called |
|---|---|
| stays with the facts | Faithfulness, groundedness |
| gives relevant steps | Answer relevance |
| uses the knowledge | Context usage |
| first place, among 5, MRR | Hit rate, recall@5, mean reciprocal rank |
| looks in the right place | Tool selection accuracy |
| asks correctly | Tool call accuracy |

## A free model instead of OpenAI

`ams_ai/adapters/local_model.py` connects the agents with Docker Model Runner. It is the only file that knows about it (*Adapter*, [ADR-007](../adr/ADR-007-ports-and-adapters-ai.md)). Three differences to OpenAI are solved there:

| Difference | Solution |
|---|---|
| llama.cpp cannot offer tools and demand a form in the same request | First the tools. When the model wants no more of them, a second request asks for the form |
| It refuses forms with long limits for texts | The limits are left out of the request. Pydantic checks them when the answer arrives |
| The vectors for the search have 768 numbers, our table 1536 | Zeros at the end. The similarity of two vectors stays the same |

How to install it: [Running it](../running.md).

## Decisions

Our own examiners instead of Ragas, DeepEval or LangSmith: [ADR-015](../adr/ADR-015-evaluation.md).

## Known limits

- Recorded data answers only the questions somebody thought of. A metric that is not in the case looks like a metric that does not exist.
- The numbers are valid for this model. OpenAI's models were never measured, because that costs money.
