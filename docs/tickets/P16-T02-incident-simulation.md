# P16-T02 - End-to-End Incident Simulation

## Goal

One command shows the whole story, on any computer with Docker and Node.js. Free of charge, and without settings.

```bash
node scripts/demo.mjs
```

It builds and starts everything, prints the addresses and a login, lets a simulated customer shop, and asks which failure you want:

| Failure | What it shows |
|---|---|
| 1. The product catalogue freezes | Detection, diagnosis, approval, automated repair, check |
| 2. The payment provider fails | A diagnosis for something that AMS cannot repair, and a dangerous proposal that is blocked |

`q` ends the demo and removes its containers and data. `--auto` approves by itself, to check the demo before showing it.

## How long it takes

Measured with the microservices on 2027-01-01, with `--auto`, in seconds after the failure:

| Step | Catalogue freezes | Payment outage |
|---|---|---|
| Incident is open | 100 | 97 |
| Diagnosis is ready | 170 | 159 |
| Repair checked, incident is resolved | 342 | 307, after the outage was ended by hand |

The end comes later than before, because an alert about a service now stays for two minutes. This keeps its consequences from opening incidents of their own ([P18-T11](P18-T11-operations.md)).

Before the services:

Measured on 2026-12-31 on a MacBook with 24 GB, in seconds after the failure. The first number is with `--auto`, the second with a click in the browser:

| Step | API freezes | Payment outage |
|---|---|---|
| Incident is open | 102 / 101 | 97 / 100 |
| Diagnosis is ready | 165 / 162 | 166 / 167 |
| Repair checked | 254 / 231 | - |
| Incident is resolved | 255 / 231 | 307, after the outage was ended by hand |

**Where does the time go?** Nearly all of it is waiting on purpose:

| Waiting | Reason |
|---|---|
| 1 minute until the alert | A short hiccup must not wake anybody |
| 1 minute until the investigation | More alerts of the same failure may follow. They belong into the same incident |
| 30 seconds before the check | Right after a restart, everything looks good for a moment |

The simulated model answers at once. **A real model needs additional time** for its 5 to 15 answers.

## How it works

The demo uses the environment of the tests (`tests/support/environment.mjs`): a Compose project of its own, `shopsphere-test`, with its own ports and new passwords each time. So it never touches your data, and it cannot run at the same time as those tests.

## A real model

```bash
node --env-file=.env scripts/demo.mjs --real-model
```

This sends the evidence to OpenAI and **costs money**. It has not been tried yet.

## What the first runs found

**A bug.** The demo stopped after the restart. Three simulated customers each opened an account *while the API was away*, and that error was not expected. Now one customer exists before the failure starts.

**A wrong runbook.** The diagnosis of the frozen API named the runbook of Redis. The simulated embeddings were the same for each text, so the search by meaning gave a random order. The search itself was right. Now texts with the same words get similar vectors, and the test of the whole system checks the names of the runbooks. Before, it only checked that there was one.

**A sentence that contradicts itself.** The card of a blocked action said "Nobody can approve it here", and below "After an approval, AMS does this itself". The second sentence is now missing there.

## Known limits

- The first start needs several minutes, because all images are built. Do it before you show it to somebody.
- The diagnoses are prepared texts. See [P16-T03](P16-T03-diagnosis-demonstration.md).
