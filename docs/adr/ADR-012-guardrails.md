# ADR-012: Guardrails as Code, in Two Services

## Status

Accepted

## Context

Agents read texts of strangers and propose changes to a running system. A language model cannot separate instructions from data reliably.

## Decision

- We assume that the model can be controlled by an attacker.
- What must not happen is prevented by ordinary code. Filters for attacks only warn.
- The AI backend cleans its input and output. AMS decides about risk and approval with its own rules, and does not trust the AI backend.
- A person decides about each action. High risks need an admin.

## Reasons

- Rules can be tested, explained and audited. A model that guards another model cannot.
- Two independent checks: a mistake in one service is not enough.

## Consequences

- Some harmless proposals are blocked or need an admin.
- The points and the forbidden words are estimates and need care.
- Names in ordinary sentences still reach OpenAI.

More: [Architecture](../tickets/P12-T01-guardrails-architecture.md), [Evaluation](../tickets/P12-T10-security-evaluation.md)
