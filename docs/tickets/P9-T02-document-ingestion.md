# P9-T02 - Document Ingestion

## Goal

Keep the knowledge base equal to its sources, without doing the same work twice.

## How it works

`Ingestion` in `knowledge/ingestion.py` runs at the start and then every ten minutes. For each source:

1. Read all documents.
2. Compare their fingerprints with those in the database.
3. Cut, embed and save what is new or changed.
4. Remove what the source no longer has.

The fingerprint is a hash of the text, **the embedding model and the version of the cutting rules**. If one of these changes, everything
is processed again by itself. Vectors of two models must never be mixed, because they cannot be compared.

## Design patterns

| Pattern | Where | Problem it solves |
|---|---|---|
| Strategy | `Source` with `Runbooks` and `FinishedIncidents` | A new source, such as Confluence in Phase 11, needs one new class |
| Idempotent processing | Fingerprints | It can run as often as it likes, and costs nothing if nothing has changed |

## Decisions

- **A document is replaced as a whole, in one transaction.** A search finds the old or the new version, never half of both.
- **A failure does not stop investigations.** They work with the older knowledge until the next attempt.
- **Email addresses are removed** from incidents before anything is stored or sent.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_ingestion.py
```
## Known limits

- A changed runbook is found only after the container is built again, because the files are part of the image.
