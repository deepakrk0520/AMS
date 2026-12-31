# P9-T05 - pgvector Integration

## Goal

Store the passages and their vectors, and find the nearest ones fast.

## Tables (`adapters/schema.sql`)

| Table | Contains |
|---|---|
| `documents` | Id, kind, title, fingerprint |
| `passages` | Section, text, `embedding vector(1536)`, `words tsvector` |

| Index | For |
|---|---|
| HNSW on `embedding` | The nearest vectors. It is approximate: very fast, and may miss a hit now and then |
| GIN on `words` | The search by keywords |

With about 30 passages, no index would be needed. They are there because finished incidents are added all the time.

## Why PostgreSQL?

| Alternative | Why not |
|---|---|
| Pinecone, Qdrant, Weaviate | One more system to run, secure and back up. They pay off with millions of vectors |
| `langchain-postgres` | Still version 0.0.x. Our adapter has about 100 lines, and the SQL can be read and explained |
| An own container for vectors | The memory of the agents (P8-T08) already has a PostgreSQL |

The container now uses the image `pgvector/pgvector:1.0.0-pg16` and a new volume, `ams-ai-pgvector-data`. If you already started Phase 8, the old
volume `ams-ai-postgres-data` is no longer used.

## No migrations

The knowledge base can be rebuilt from its sources at any time. To change its tables, drop them and restart the service. This is different from the
databases of the shop and of AMS, where the data exists only once.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_knowledge_base.py
```
The test starts a real PostgreSQL with pgvector, so Docker has to run.
