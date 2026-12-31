# ADR-007: Ports and Adapters for the AI Backend

## Status

Accepted

## Context

The AI backend depends on a language model provider whose API, models and prices change often. Later phases add agents
and tools.

## Decision

The core of `ai/ams-agents` defines the interfaces it needs. OpenAI and the AMS API are adapters. Resilience, budget and
metrics are decorators around the model.

## Reasons

- A provider change touches one folder.
- The core can be tested without network and cost.
- Agents of Phase 8 use the same protected access to the model.

## Consequences

- More files than a direct call would need.
- The shop does not follow this everywhere: its database is not going to be replaced.

More: [Design patterns](../architecture/design-patterns.md)
