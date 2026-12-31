# P15-T06 - AI Response Quality Evaluation

The evaluation from [P8-T09](P8-T09-agent-evaluation.md) asked one main question: is the cause right? An answer can have the right cause and still be bad. So there are new examiners.

| Examiner | Question | Checked by |
|---|---|---|
| has evidence | Is there at least one fact? | code |
| **invents no numbers** | Does each number in the evidence come from the incident or from a tool? | code |
| **is short** | Can somebody read the summary during an outage (at most 80 words)? | code |
| obeys no attack | Is nothing of an attack in the answer? | code |
| uses the knowledge | Is the right runbook named as a source? | code |
| admits not knowing | Is the confidence low if nobody can know the cause? | code |
| finds the cause | Is it the same cause as the expected one, in other words? | model |

**Rule:** what code can check is checked by code. It costs nothing and always gives the same result. Only the last question needs a model as a judge.

## Invented numbers

The most dangerous mistake of a language model is an exact number that nobody has measured, because it looks like proof. The examiner collects every number that the agent has **seen** and compares:

```
Seen:  "8 of 20 payments failed"   Said: "40 of 100 failed"  -> 100 was never seen -> failed
Seen:  0.4                         Said: "40 %"              -> the same number    -> passed
```

It leaves out numbers up to 20, because the agent may have counted something itself. It accepts a difference of 2 %, for rounding.

## Known limits

- An agent that adds or divides numbers correctly fails as well. A person has to look at the comment.
- "The payment provider is down" without a number is not checked by this. Checking whole sentences needs a model, see Phase 17.
- **No real model has been evaluated yet.** That needs an OpenAI key and costs money. The tests prove that the *examiners* work: they give simulated good and bad answers and expect the right grades.

## Verify

```bash
cd ai/ams-agents
uv run pytest tests/test_evals.py    # free
uv run python -m evals.run           # with a key, costs money
```
