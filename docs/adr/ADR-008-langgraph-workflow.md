# ADR-008: Fixed LangGraph Workflow with LangChain Agents

## Status

Accepted. Changes a part of [ADR-007](ADR-007-ports-and-adapters-ai.md). Since [ADR-020](ADR-020-parallel-specialists.md), three agents collect the evidence at the same time.

## Context

An investigation needs several specialised agents. It takes minutes, costs money, and must survive a restart. Its way must
stay explainable to the people who approve the actions.

## Decision

- A fixed LangGraph graph decides who works next. The agents are LangChain agents with one task each.
- LangChain's `BaseChatModel` is the port for the language model. Our own port `LanguageModel` is removed. Budget, breaker
  and metrics are LangChain middleware.
- PostgreSQL keeps the state of running investigations.
- The ports `Incidents` and `Telemetry` stay our own.

## Reasons

- The steps are always the same, so a model as supervisor would add cost and uncertainty, and no benefit.
- An agent asks the model many times by itself. Protection works only inside of its loop.
- LangGraph brings checkpoints and resuming, which would be a lot of code of our own.

## Consequences

- The core now depends on LangChain and LangGraph. Leaving them would mean rewriting `agents/` and `workflow.py`.
- One more database runs in the profile `ai`.
- New steps, such as the search in a knowledge base in Phase 9, become a new node or a new tool.

More: [Design patterns](../architecture/design-patterns.md), [P8-T07](../tickets/P8-T07-orchestration.md)
