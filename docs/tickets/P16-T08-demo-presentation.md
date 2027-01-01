# P16-T08 - Project Demo and Presentation

## Preparation

| When | What |
|---|---|
| The day before | `node scripts/demo.mjs --auto`. It builds the images and shows that everything works |
| 10 minutes before | `node scripts/demo.mjs`, wait for the menu, log in to AMS in the browser |
| | Close programs that need much memory. Have the [pictures](../images) at hand, in case something goes wrong |

## The script: a little more than five minutes

The failure needs nearly six minutes from beginning to end. So **choose `1` one minute before you begin to speak.** The times below count from your first sentence. Open these tabs before: shop, AMS, the [architecture](../architecture/system-architecture.md) and the [evaluation](../images/evaluation.png).

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the shop. The failure has been running for a minute | "This is a web shop made of microservices, with Spring Boot and React. I have just frozen the product catalogue. The process still exists, so Docker does not notice anything. People can still open their cart and their orders." |
| 0:20 | Show the diagram of the architecture | "The second system is the interesting one. It watches the shop, explains failures and repairs some of them. The shop does not know that it exists." |
| 0:50 | Open the incident in AMS | "Prometheus waited one minute, so that a hiccup wakes nobody. Now there is an incident." |
| 1:10 | Point at the agents | "Three specialists look at logs, metrics and the database at the same time. A lead finds the cause, and a planner proposes a repair. The one that reads logs cannot propose anything, because logs contain texts of strangers." |
| 2:00 | Open the diagnosis | "The evidence is real, from this moment. The sentences are prepared: for the stage I use a simulated model, so it is fast and always the same." |
| 2:20 | Open the action | "The risk comes from rules, not from the AI, because the AI can be tricked. In my tests, one planted log line did mislead it." |
| 2:35 | Click "Approve and run" | "Nothing runs without a person. A separate small program restarts the container. It knows only two operations." |
| 2:50 | Show the evaluation | "Is the AI any good? I measured it with a free model on this laptop. It finds 27 of 33 causes in invented incidents. I also measured my own improvement: parallel agents were not more accurate here, and slower. Without the measurement I would have believed the opposite." |
| 3:40 | Show the table of the [resilience tests](P18-T12-system-tests.md) | "While it works: I also break parts during purchases, and check that no order and no payment is lost." |
| 5:00 | Show the resolved incident | "AMS does not believe that a restart helps. It checked that the alerts have ended." |
| 5:15 | | "It is a learning project. It has never run for real customers, and I can tell you what is missing for that." |

The times come from a run of the demo ([P16-T02](P16-T02-incident-simulation.md)): incident after about 100 seconds, diagnosis after about 170, and the end about 170 seconds after the approval. If you are faster than the system, talk about the checkout: how money is never taken twice.

**Practise it twice aloud.** The sentences are only a proposal. In your own words they sound better.

### With the real model

`node scripts/demo.mjs --local-model` shows real answers. It needs several minutes more, and the answers differ each time. So it is good for a long talk, and risky for five minutes. Results of a run: [P17-T12](P17-T12-end-to-end-resolution.md).

## If something goes wrong

| Problem | Do |
|---|---|
| The demo does not start | Show the pictures below, and tell the same story |
| No incident after three minutes | Open Prometheus, page "Alerts". Explaining how you search for a problem is a good demo, too |
| Somebody asks about a real model | "A free one is measured: 27 of 33 causes. OpenAI's models are possible, but I never paid for a test." |

## Slides, if you need them

| Slide | Content |
|---|---|
| 1 | The problem: at night, something breaks. Who finds out why? |
| 2 | The story in five steps, as in the [README](../../README.md) |
| 3 | Architecture: the diagram with the containers |
| 4 | The checkout across five services: how money is never taken twice |
| 5 | The agents, and what each one may not do |
| 6 | Guardrails: assume that the model has been tricked |
| 7 | Tests: frozen service, killed services, 500 requests per second, and the evaluation of the AI |
| 8 | What is missing, and what I would do next |

The last slide is the strongest one. It shows that you know the limits.

## Pictures

| | |
|---|---|
| ![Overview of AMS](../images/dashboard.png) | ![Incident](../images/incident.png) |
| ![Diagnosis](../images/diagnosis.png) | ![Approval](../images/approval.png) |
| ![What happened](../images/timeline.png) | ![Payment outage](../images/payment-diagnosis.png) |
