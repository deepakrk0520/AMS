# ADR-020: Parallel Specialists with a Lead

## Status

Accepted. Changes one step of [ADR-008](ADR-008-langgraph-workflow.md). The fixed graph stays.

## Context

One agent collected all evidence, with 13 tools for logs, metrics and the database. It asked one question after the other. Each question sends the whole conversation again, so every result of a tool was read many times, also by questions that had nothing to do with it.

## Decision

- Three specialists collect evidence at the same time: **logs**, **metrics** and **database**. Each has its own prompt and only its own 3 to 6 tools, plus the search in the runbooks.
- The agent for the diagnosis becomes the **lead**. It alone sees all findings. If it is not sure, it writes down who should answer which question, and only those specialists work again.
- If one specialist gives no usable answer, the others go on. The analysis then carries a warning.
- The graph in Python still decides who works next. The lead fills in a form, and code reads it.

## Alternatives

| Alternative | Why not |
|---|---|
| One agent with all tools, as before | Simple and cheap. But the work can only happen one after the other, and the results of all tools share one conversation |
| One agent that calls several tools at the same time | It did that already, when it knew the questions in advance. It still has to read everything in one conversation |
| A supervisor model that decides freely whom to call | One more model call for each decision, and nobody can promise that it ends |
| One agent for each service of the shop | Nine agents. The cause is often between two services, and then no one sees both |
| Agents in separate programs (A2A protocol) | Useful when teams or companies share agents. Here it would only add a network between two functions |

## Consequences

- **More tokens.** All three read the incident and the runbooks. With a paid model that is the price for the shorter time.
- **On one computer the time does not shrink by three**, because all agents share one processor. The [measurement](../tickets/P20-T06-results.md) showed even more: with the free model on a Mac, an investigation takes **134 seconds instead of 98**, and finds about as many causes as before. It was kept because of the separation, because no harmful proposal was left, and for models with more capacity.
- No specialist sees what the others find. Connecting the findings is the job of the lead.
- The daily budget is checked before each question. Three questions at the same moment can go over the limit by the price of two.

More: [P20-T02](../tickets/P20-T02-parallel-specialists.md)
