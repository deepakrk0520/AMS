# P9-T06 - Semantic Search and Retrieval

## Goal

Find the right passage, whether the question uses the same words or not.

## Two searches at once (hybrid search)

| Search | Good at | Bad at |
|---|---|---|
| By meaning (vectors) | Other words, whole sentences | Exact names such as `DatabasePoolExhausted` |
| By words (full-text search) | Names of alerts, metrics and errors | Synonyms |

Incidents need both, so both run in **one SQL statement**.

## How the results are combined

The two searches give scores that cannot be compared. **Reciprocal Rank Fusion** therefore uses only the places:

```
score = 1 / (60 + place by meaning) + 1 / (60 + place by words)
```

A passage that is good in both lists wins.

## Details

- By words, one common word is enough. By default PostgreSQL wants all of them, which a long question never fulfils.
- Vectors below a similarity of 0.25 are ignored: no knowledge is better than wrong knowledge.
- Everything a user or model writes is a parameter of the SQL statement and never a part of it.

| Alternative | Why not now |
|---|---|
| Re-ranking the hits with a model | Better order, but one more request each time. First measure whether it is needed |
| Letting a model rewrite the question | The alerts already contain precise words |

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_knowledge_base.py
```
## Known limits

- The limit of 0.25 is a first guess. It has to be checked with real embeddings ([P9-T09](P9-T09-rag-evaluation.md)).
- English texts only.
