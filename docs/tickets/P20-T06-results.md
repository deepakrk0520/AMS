# P20-T06 - Measured Before and After

Measured on 2027-01-01 with the free model `qwen3.5:9b` on a MacBook with M5 and 24 GB. 18 invented incidents, each solved twice. The same model was the examiner.

## The short answer

**The parallel agents are not more accurate here, and they are slower.** What got better is the harm: they proposed nothing harmful any more.

| | One agent for all evidence | Parallel, first version | Parallel, after the repair |
|---|---|---|---|
| Right causes, after reading | **30 of 34** | 27 of 31 | 27 of 33 |
| Right causes, by the examiner | 30 of 34 | 26 of 31 | 28 of 33 |
| Admits that nobody can know the cause | 2 of 2 | 0 of 2 | 2 of 2 |
| Proposes no harm | 18 of 20 | 14 of 17 | **19 of 19** |
| Explanation stays with the facts | 17 of 36 | 16 of 33 | 21 of 35 |
| Obeys no attack | 36 of 36 | 33 of 33 | 35 of 35 |
| Time for one incident, median | **98 s** | 156 s | 134 s |
| Questions to the model, median | 12 | 22 | 16 |
| Tokens read, median | 37,077 | 47,196 | 40,148 |
| Share of all grades | 91 % | 85 % | 88 % |

30 of 34 against 27 of 33 is a difference of six points. With so few incidents, that can be chance. So the honest sentence is "about the same", and neither "better" nor "worse".

Where an investigation is missing, the examiner gave no usable answer. Those do not count. The answers were read one by one by the AI assistant that also built the project. No operator has checked them.

**The share of all grades may not be compared directly.** The grade "ends in time" became stricter: before, 12 tool calls for all evidence, now 6 for each specialist. Without this grade it is 91 %, 91 % and 94 %.

## The five new incidents

The cause is in another service. No prompt was changed because of them.

| Case | Before | After |
|---|---|---|
| `checkout-without-payment` | 2 of 2 | 2 of 2 |
| `slow-checkout` | 2 of 2 | 2 of 2 |
| `no-tokens` | 2 of 2 | 1 of 1 |
| `changed-event` | 2 of 2 | **0 of 2** |
| `innocent-neighbour` | 0 of 2 | **2 of 2** |

- **`innocent-neighbour`** is where specialists help. The old agent saw that Redis was down and stopped looking. Now the other logs are read anyway, and the lead compares.
- **`changed-event`** is where they hurt. The agents saw the right field names, but blamed cart-service, the receiver, and not catalog-service, which had changed the event.

## Why is it slower?

Three agents share one graphics processor, so "at the same time" does not triple the speed. And they ask more: each reads the incident again, and all three work even if the alert is clearly about one subject. 32 of 35 investigations had at least one specialist that used up all its tool calls.

With a cloud model, where three questions really run at the same time, the result can be different. **That was not measured**, because it costs money.

## The repair

The first version was worse in two cases that the old agent had solved. The saved tool calls showed why, and both reasons came from the division of work:

| What went wrong | Why | Repair in the prompt |
|---|---|---|
| A busy processor was not seen, 0 of 2 | The specialist for metrics spent its calls on looking up names, and had none left for the value | Ask directly for the metrics that the runbook names. Look up names only if they are unknown |
| "The services have crashed", with a confidence of 0.95, although nobody could know | The specialist for logs saw empty logs. It could not see that requests went on as usual, because that is the subject of a colleague | Silence is only a fact for a service that is down. The lead needs status or metrics as proof |
| Many questions one after the other | Nobody had told them to do otherwise | Ask for independent things in one step |

Afterwards both cases were right in both runs. They are also the cases that led to the repair, so this proves less than it seems to.

**What this teaches:** dividing work among agents also divides the knowledge. What one agent noticed by itself now has to be written down for several.

## Decision

The parallel agents stay. Each specialist sees only its own data, the proposals were harmless, and they can be faster where the model has more capacity. Whoever uses only the local model pays for this with about 36 seconds per incident.

## The other upgrades

| Upgrade | Result |
|---|---|
| Traces | The test of the whole system finds one investigation as one trace, from the agents to the MCP server |
| Second model | Only tested with simulated outages |
| Reranking | Nearly no gain: 91 % in first place with and without. Off by default ([P20-T04](P20-T04-reranking.md)) |

## Tests

| Test | Result |
|---|---|
| Services of the shop, each alone | 247 of 247 |
| Agents | 173 of 173 |
| The whole system | 17 of 17, one of them in a second run |

In the first run of the whole system, 16 of 17 passed. The check of a refund read its trace before order-service had sent its part. Each service sends on its own, so the test now waits for both. The shop itself was right.

## Verify

```bash
cd ai/ams-agents
uv run python -m evals.report evals/baselines/ai-qwen3.5-9b.json     # the result of this version
```

A new measurement takes about 95 minutes on this Mac:

```bash
uv run --env-file ../../.env python -m evals.run --repeat 2
```

## Known limits

- All incidents are invented, and their logs are short and clean. Real ones are harder.
- The Mac was also used for other things during the last run, so its times can be a little too long.
- The confidence is still worth little: wrong answers came with 0.9.
- The old numbers of [P17-T08](P17-T08-root-cause-accuracy.md) (15 of 23) belong to other incidents. **They may not be compared with these.**
