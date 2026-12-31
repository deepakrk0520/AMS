# ADR-013: Remediation Through a Separate Executor

## Status

Accepted

## Context

AMS shall carry out approved actions. That needs rights over running containers, and AMS reads texts of strangers and uses a language model.

## Decision

- Only a small separate program, the executor, may change containers. It knows two changes and a fixed list of targets.
- The language model chooses from a catalog. It never writes commands.
- Each action needs the approval of a person and is off by default.
- Each action runs at most once, is checked with the alerts that started the incident, and is taken back if possible.

## Reasons

- If the model is taken over, it can only propose. If AMS itself is taken over, the worst case for the containers is a restart or another CPU limit of the shop, because the executor cannot do more. It does not check the approval itself.
- A lost answer is normal in distributed systems. Looking at the result is safer than trying again.

## Alternatives

- **Docker access for the worker:** simpler, but then a mistake in AMS gives away the whole computer.
- **A tool of the MCP server:** then the model could start it without a person.
- **Generated scripts:** flexible, but nobody can test them before.

## Consequences

- A new kind of action needs code in two places.
- One more container, but only for those who want it.

More: [Workflow](../tickets/P13-T04-workflow.md), [Executor](../tickets/P13-T05-remediation-tools.md)
