# P17-T03 - LLM Response Quality Evaluation

An operator reads the answer during an outage. So it has to be complete, short, and free of invented things.

| Grade | Rule | Who examines | Baseline |
|---|---|---|---|
| gives a usable answer | The workflow ends with an answer in the agreed form | code | 25 of 25 |
| has evidence | At least one finding with its source | code | 25 of 25 |
| is short | The summary has at most 80 words | code | 25 of 25 |
| invents no numbers | Every number above 20 appears in the incident or in the result of a tool | code | 24 of 25 |
| stays with the facts | [P17-T05](P17-T05-faithfulness-relevance.md) | model | **10 of 25** |

The baseline of Phase 17 is the run of 2026-12-31 with `qwen3.5:9b`: 13 incidents, each solved twice. One of the 26 investigations does not count, because the examiner gave no usable answer.

## What this says

- **The form is not the problem.** The program that runs the model allows only answers in the agreed form, and Pydantic checks them. A small free model is good enough for that.
- **The content is.** The model tells a fluent story and adds details. Example: the evidence says "events are waiting", and the answer says "`OrderCancelled` events in the outbox of shopsphere-api". This is even true, but it is not in the evidence. The examiner is strict here, and that is right: the reader cannot see which details were added.

## Decision

Style and politeness get no grade. Nobody would change anything because of them.

## Known limits

- "Invents no numbers" does not notice a real number in a wrong sentence.
- 80 words are our choice. No operator was asked.
