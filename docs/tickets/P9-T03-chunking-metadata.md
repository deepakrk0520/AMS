# P9-T03 - Document Chunking and Metadata

## Goal

Cut documents into passages that can be found and understood on their own.

## Why cut?

One vector for a whole document mixes all its topics, so it matches nothing well. And the model would have to read, and we to pay for,
ten pages to use one paragraph.

## Rules (`knowledge/chunking.py`)

1. **One passage for each section** (`##`). The author has already put together what belongs together.
2. Sections longer than 1500 characters are cut further, with an overlap of 200, so no sentence loses its context.

| Alternative | Why not |
|---|---|
| Fixed length, for example every 500 characters | Cuts through the middle of a list of steps |
| Cutting by meaning, with a model | Expensive, and our documents have headings |

## Metadata

| Field | Used for |
|---|---|
| `document_id` | Replace and remove |
| `kind` | Compare each source on its own |
| `title`, `section` | Shown to the agents, and in AMS |
| `fingerprint` | Notice changes |

**The title is embedded together with the passage.** "Start it again" alone does not say *what* to start.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_ingestion.py
```
