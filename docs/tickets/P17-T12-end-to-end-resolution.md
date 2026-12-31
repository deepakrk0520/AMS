# P17-T12 - End-to-End Incident Resolution Evaluation

The other evaluations use recorded data. Here the complete system runs, with 24 containers, real alerts, real logs and the real model `qwen3.5:9b`.

```bash
node scripts/demo.mjs --auto --local-model
```

## Result

One run on 2027-01-01, in seconds after the failure:

| Step | The API freezes | The payment provider fails |
|---|---|---|
| Incident is open | 99 | 110 |
| Diagnosis is ready | 664 | 698 |
| Repair is checked, incident is closed | 734 | - |

| | The API freezes | The payment provider fails |
|---|---|---|
| Diagnosis | "The process hung or was killed silently", 40 % sure | "A fault simulation named PAYMENT_OUTAGE was started", 95 % sure |
| Right? | Yes, and honest: the logs show nothing | Yes. It even found our simulation in the log |
| Proposal | Restart the API | Stop the simulation |
| Risk by AMS | 50 points, 20 of them because the cause is uncertain | 50 points, a person has to do it |
| Afterwards | Approved by the script, restarted, checked, closed | Ended by the script |

So the whole way works with a real model: failure, alert, evidence, cause, proposal, approval, repair, check.

## Where does the time go?

The first investigation took 505 seconds. The same failure as a recorded case took 218 and 342 ([P17-T14](P17-T14-cost-latency.md)). There were two rounds, and real logs are longer: up to 10,000 tokens for one question. While the model reads a long result, nothing happens for almost a minute. The final answer needs even longer, because the model has to read everything again.

A smaller limit for the result of a tool would help most. It would also hide more of the logs from the agent, so it needs a complete evaluation first.

## What the run found

**The incident closed too early.** The payment incident was closed after 270 seconds, while the outage went on. A sign-in ends after 15 minutes, also that of the simulated customer. So nobody bought anything any more, and nothing failed. Now the demo signs in again. This would also have hit a presenter who waits 15 minutes before the first failure.

The lesson for real systems: **no errors can also mean no customers.** An alert for missing orders would notice that. ShopSphere does not have one.

## Known limits

- One run, two failures. That proves that it can work, not how often.
- The payment outage was an easy one: the log of the simulation names it.
- The approval was given by a script. No person has judged the proposals.
