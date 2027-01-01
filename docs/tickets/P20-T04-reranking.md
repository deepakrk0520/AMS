# P20-T04 - Reranking in the Knowledge Base

## Goal

Put the best passage first. The search finds the right document nearly always among the first five, but not always at the top.

## How it works

```
question -> search by words and by meaning -> 20 candidates -> reranker reads question and passage together -> the best 5
```

| Stage | Compares | Speed | Exactness |
|---|---|---|---|
| Search (bi-encoder) | Two vectors. That of the passage was made before anybody asked | Fast, for the whole knowledge base | Good |
| Reranking (cross-encoder) | The question and the passage, read together | Slow, so only for 20 | Better |

**Patterns.** `RerankedKnowledge` is a *Decorator*: a knowledge base around a knowledge base. The agents do not know whether it is there. `Reranker` is a *port*, and `HttpReranker` its *adapter*. llama.cpp, vLLM and several cloud services speak this protocol.

**If the reranker is away**, the search keeps its own order. A slightly worse order is no reason to stop an investigation.

Each reranking is a span with its scores in the [trace](P20-T03-ai-tracing.md).

## Use it

It is **off** until a model is named. This one is free, needs 639 MB, and runs in Docker Model Runner:

```bash
docker model pull hf.co/ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF
```

```bash
docker model configure --mode reranking --context-size 8192 huggingface.co/ggml-org/qwen3-reranker-0.6b-q8_0-gguf
```

```bash
# .env
AI_RERANKER_MODEL=huggingface.co/ggml-org/qwen3-reranker-0.6b-q8_0-gguf
```

The small context is necessary. Without it, the model reserves room for 40,960 tokens, and the graphics memory of a Mac with 24 GB is too small for all three models.
To remove it again: `docker model rm huggingface.co/ggml-org/qwen3-reranker-0.6b-q8_0-gguf`

## Is it worth it? Not here

Measured with the 22 questions of `evals/questions.json`:

| Search | Right document first | Among the first five | MRR |
|---|---|---|---|
| Words | 64 % | 95 % | 0.77 |
| Words and meaning | 91 % | 100 % | 0.94 |
| Words and meaning, then reranked | 91 % | 100 % | 0.95 |

The search was already good, so there was nearly nothing left to gain. The agents read five passages anyway, and the right one is always among them. That is why it stays **off by default**. It becomes interesting with hundreds of documents that resemble each other.

## Alternatives

| Instead | Why not |
|---|---|
| Ask the chat model to sort | One more slow question for each search |
| A Python library with the model inside | Brings PyTorch into the image, several GB. The model server is already there |
| A cloud service | Costs money, and the texts leave the computer |

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_reranking.py
uv run python -m evals.retrieval --local --reranker huggingface.co/ggml-org/qwen3-reranker-0.6b-q8_0-gguf
```
