# P16-T03 - AI Diagnosis Demonstration

## Where to look

Start the [demo](P16-T02-incident-simulation.md), choose a failure, and open the link "The agents have a diagnosis".

![Diagnosis of the frozen API](../images/diagnosis.png)

| Part of the page | Comes from |
|---|---|
| Summary, causes with confidence, chain of causes | The diagnosis agent |
| Evidence | The tools. The sentences are prepared, the numbers and the log line are real, from this moment |
| Sources | Runbooks and earlier incidents, found by the search |
| Next steps | The planning agent |
| Warnings | The guardrails |

## What is real, and what is not?

| Real | Prepared |
|---|---|
| The failure, the alert, the incident | The sentences of the diagnosis |
| The questions to Prometheus, Loki and the database, and their answers | Which tools are asked |
| The search in the runbooks by words | The confidence of 90 % |
| | The search by meaning. It only compares words, too |
| The graph, the checks, saving | |

Each summary begins with "Simulated model:", so nobody can mistake it for the work of an AI. The line below still names the model from the settings, because the program does not know about the simulation. **Say this in a presentation, too.**

The simulated model lives in `tests/support/fake-openai.mjs`. It speaks the same protocol as OpenAI, so the program does not know the difference. Only the address is another one.

## Verify

```bash
cd ai/ams-agents && uv run pytest tests/test_workflow.py
```

## Known limits

- Whether a real model finds the cause: [P17-T08](P17-T08-root-cause-accuracy.md).
