# P9-T01 - Knowledge Base Foundation

## Goal

Give the agents the knowledge that a new colleague would also need: how this shop works, and what helped last time.

## Why?

A language model knows a lot about Redis and PostgreSQL, but nothing about *this* shop. It does not know that the shop works
without Redis, or that nobody may empty the table `outbox_messages`. **RAG** (retrieval-augmented generation) means: search for the
right text first, then give it to the model together with the question.

## What it contains

| Kind | From | Contains |
|---|---|---|
| `runbook` | `ai/ams-agents/runbooks/*.md` | Symptoms, checks and solutions, one file for each of the nine alerts |
| `incident` | AMS, the latest 200 finished incidents | What happened, what people wrote, which actions they approved or rejected |

## The AI must not learn from itself

An analysis of the AI can be wrong. If it became knowledge, the next analysis would repeat the mistake with more confidence.
Therefore:

- Only incidents in which **a person** wrote or decided something become knowledge.
- The causes that the AI suspected are marked as "not confirmed".

So a useful comment when closing an incident makes the next diagnosis better.

## The way of a document

```
source -> new or changed? -> cut into passages -> embeddings -> PostgreSQL -> search -> agents
 P9-T01        P9-T02             P9-T03            P9-T04        P9-T05      P9-T06    P9-T07
```

## New in AMS

`GET /ai/incidents/finished` delivers finished incidents with notes and decisions.

## To add a runbook

Create a Markdown file in `runbooks/`. The first line is `# Title`; each part starts with `##`. Name the alert in the title. Then build the
container again.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_ingestion.py
```
