# P9-T04 - Embedding Generation

## Goal

Turn texts into numbers that can be compared by meaning.

## What is an embedding?

A list of 1536 numbers, in other words a point in a space. Texts with a similar meaning are close to each other. "The bank interface
times out" is close to "The payment provider does not answer", although they share hardly a word.

## Model

| Model | Dimensions | Price per million tokens |
|---|---|---|
| **`text-embedding-3-small`** (chosen) | 1536 | $0.02 |
| `text-embedding-3-large` | 3072 | $0.13 |

Source: OpenAI's [guide](https://developers.openai.com/api/docs/guides/embeddings) and
[prices](https://developers.openai.com/api/docs/pricing), read on 2026-12-31. The small model is enough for short English texts. Whether the large
one finds more can be measured with [P9-T09](P9-T09-rag-evaluation.md).

## How it works

`OpenAiEmbeddings` implements the port `Embeddings`. It uses OpenAI's library directly, because LangChain's class does not report the used
tokens. Tokens and cost appear in the same metrics as those of the agents, with `agent="embedding"`.

## Decisions

- **Embeddings do not count for the daily budget.** All runbooks together cost far less than one cent.
- **An outage pauses the investigation** like an outage of the language model. It goes on at the same step.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_knowledge_base.py
```
## Known limits

- The models of OpenAI were never measured. A free model on this computer was: [P17-T04](P17-T04-rag-retrieval.md).
