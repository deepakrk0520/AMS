# ADR-009: Knowledge Base in PostgreSQL with Hybrid Search

## Status

Accepted

## Context

The agents need knowledge about this shop: runbooks, and experience from earlier incidents. Questions contain exact names of alerts as well as free
descriptions. The collection is small and grows slowly.

## Decision

- Vectors are stored with pgvector in the PostgreSQL that the AI backend already has.
- A search combines meaning and keywords with Reciprocal Rank Fusion, in one SQL statement.
- The workflow searches at two fixed points. The evidence agent can search on its own, too.
- Incidents become knowledge only if a person wrote or decided something.

## Reasons

- No further system to run. Text, metadata and vectors change in one transaction.
- Each search alone has a clear weakness: vectors miss exact names, and keywords miss synonyms.
- Without the rule about people, the AI would confirm its own mistakes.

## Consequences

- With millions of passages, a special vector database could become necessary. Only `PostgresKnowledge` would change.
- A change of the embedding model processes all documents again, and may need another number of dimensions.
- The quality of the knowledge depends on people who write runbooks and comments.

More: [Design patterns](../architecture/design-patterns.md), [P9-T06](../tickets/P9-T06-semantic-search.md)
