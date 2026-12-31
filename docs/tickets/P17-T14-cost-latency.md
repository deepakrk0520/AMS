# P17-T14 - LLM Cost, Latency and Token Usage Monitoring

[P15-T09](P15-T09-cost-monitoring.md) counts what the running system spends. This ticket adds the same numbers to each evaluation. A prompt that is 2 % better and three times slower is not a better prompt.

## Baseline

`qwen3.5:9b` on a MacBook with an M5 and 24 GB:

| One investigation | In the middle | Most |
|---|---|---|
| Time | 143 s | 342 s |
| Questions to the model | 12 | 23 |
| Tokens read | 30,310 | 63,089 |
| Tokens written | 1,063 | 3,113 |
| Cost | 0 USD | 0 USD |

## What this says

- **For one written word, the model reads about 30.** Each question sends the whole conversation again, with all results of the tools. Shorter results save more than shorter answers.
- **The second round is expensive.** Investigations with two rounds read about twice as much.
- **Charger or battery decides.** On battery, the same model wrote about 14 tokens per second instead of about 30.
- **Two and a half minutes are fine here.** An operator needs that long to open the laptop. For a chat it would be too slow.

## Decisions

- **The median, not the average.** One slow investigation would hide the normal ones.
- **Time has no goal.** It depends on the computer, so a slower laptop would turn the report red without a reason. The table shows it.
- **"Stays cheap" has a goal**: at most 0.50 USD. With the free model it always passes. It is meant for OpenAI.

## Known limits

- The prices of OpenAI are in the code, but they were never compared with a real bill.
- The model answers one investigation after the other. Several at the same time would wait for each other.
