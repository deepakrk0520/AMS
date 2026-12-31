# P17-T04 - RAG Retrieval Evaluation

Before the agents think, the knowledge base has to find the right document. That can be measured alone, and much faster.

```bash
cd ai/ams-agents
uv run python -m evals.retrieval --only-words    # without a model
uv run python -m evals.retrieval --local         # with embeddinggemma on this computer
```

## Result

21 questions, 11 runbooks. Ten questions are the texts of alerts. The others use words that the runbook does not contain, for example "Pages load like treacle since this morning".

| Search | Right document first | Among the first 5 | MRR |
|---|---|---|---|
| by words | 81 % | 100 % | 0.87 |
| by meaning | 90 % | 100 % | 0.94 |
| **both together** | **90 %** | **100 %** | **0.95** |

*MRR* (mean reciprocal rank): 1 for the first place, 1/2 for the second, 1/3 for the third, and then the average.

## What this says

- **Both together are best.** That is how the search works since [P9-T06](P9-T06-semantic-search.md). Until now it was a guess, now it is measured.
- **The search by words is a good safety net.** If the model for the vectors is away, the right document is still among the first five.
- The agents get five passages. So a second place does no harm, and "among the first 5" is the number that matters.

## Goals

0.80 for words, 0.85 for both. Below that, the command ends with exit code 1.

## Known limits

- 11 runbooks are few. With hundreds of documents, 100 % among the first five will not stay.
- Another model for the vectors needs a new index, because vectors of two models cannot be compared.
- `text-embedding-3-small` of OpenAI was never measured.
