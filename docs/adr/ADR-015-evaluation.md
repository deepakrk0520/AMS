# ADR-015: Our Own Small Evaluation, with Local Models

## Status

Accepted

## Context

The answers of the agents have to be measured after each change of a prompt, tool or model. The project must stay free of charge. The roadmap names Ragas, DeepEval and LangSmith.

## Decision

- Our own examiners in `ai/ams-agents/evals`: about 600 lines of Python, without a new library.
- Code examines whatever code can examine. A language model examines only meaning.
- The free model `qwen3.5:9b` on the same computer (Docker Model Runner) is candidate and examiner. OpenAI stays possible, also only for the examiner (`--judge`).
- The examiner has to pass an exam itself, with answers that are known.

## Reasons

- Most of our questions are special: did the agent use the right tool, did it propose a harmful repair, did it obey an attack? No library knows them. We would write these examiners anyway.
- The three questions for a model are three short prompts. Everybody can read why a grade was given.
- We tried a second model as examiner, `gemma3:4b`. It would be independent, but in the exam it was right only 39 times of 45, and `qwen3.5` 44 times. A good examiner is worth more than an independent one, and code does most of the grading anyway.

## Alternatives

| | What it is | Why not here |
|---|---|---|
| Ragas | Library with metrics for RAG, for example faithfulness | We use its idea (share of supported statements), but need only two of its metrics |
| DeepEval | Library that turns metrics into tests, similar to Pytest | A good choice for a team that starts from nothing. Our cases, recordings and tests already existed |
| LangSmith | Service that stores runs and evaluations | Sends incidents, logs and prompts to another company. Free only up to 5,000 traces per month and for one person ([prices](https://www.langchain.com/langsmith-pricing), 2026-12-31) |

## Consequences

- No account, no cost, and no text leaves the computer.
- We have to maintain the examiners, and there is no ready-made history of all runs. A result is a JSON file.
- The names of our grades are not the usual ones. [P17-T01](../tickets/P17-T01-evaluation-architecture.md) translates them.
- A model that examines itself may like its own answers. So the causes of a new baseline are also read by a person ([P17-T08](../tickets/P17-T08-root-cause-accuracy.md)).
