# P16-T08 - Project Demo and Presentation

## Preparation

| When | What |
|---|---|
| The day before | `node scripts/demo.mjs --auto`. It builds the images and shows that everything works |
| 10 minutes before | `node scripts/demo.mjs`, wait for the menu, log in to AMS in the browser |
| | Close programs that need much memory. Have the [pictures](../images) at hand, in case something goes wrong |

## The script: five minutes

The failure needs about four minutes from beginning to end. So **start it first, and explain while you wait.** Open these tabs before: shop, AMS, the [architecture](../architecture/system-architecture.md) and the [evaluation](../images/evaluation.png).

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the shop. Choose `1` in the terminal | "This is a web shop that I built with Spring Boot and React. I have just frozen its API. The process still exists, so Docker does not notice anything." |
| 0:20 | Show the diagram of the architecture | "The second system is the interesting one. It watches the shop, explains failures and repairs some of them. The shop does not know that it exists." |
| 0:50 | Point at the agents | "Three agents in a fixed order: collect evidence, find the cause, propose a repair. The one that reads logs cannot propose anything, because logs contain texts of strangers." |
| 1:45 | Open the incident in AMS | "Prometheus waited one minute, so that a hiccup wakes nobody. Now there is an incident." |
| 2:00 | Show the evaluation | "Is the AI any good? I measured it with a free model on this laptop. It found 15 of 23 causes. The reason for most mistakes was one word in my prompt. After the repair, the four weak cases went from 1 to 7 of 8." |
| 2:50 | Open the diagnosis | "The evidence is real, from this moment. The sentences are prepared: for the stage I use a simulated model, so it is fast and always the same." |
| 3:10 | Open the action | "The risk comes from rules, not from the AI, because the AI can be tricked. In my tests, one planted log line did mislead it." |
| 3:25 | Click "Approve and run" | "Nothing runs without a person. A separate small program restarts the container. It knows only two operations." |
| 3:40 | Show the table of the [resilience tests](P15-T04-resilience-testing.md) | "While it works: I also break parts during purchases, and check that no order and no payment is lost." |
| 4:30 | Show the resolved incident | "AMS does not believe that a restart helps. It checked that the alerts have ended." |
| 4:45 | | "It is a learning project. It has never run for real customers, and I can tell you what is missing for that." |

The times come from two runs of the demo ([P16-T02](P16-T02-incident-simulation.md)): incident after about 100 seconds, diagnosis after about 165, and the end about 70 seconds after the approval. If you are faster than the system, talk about the checkout: how money is never taken twice.

**Practise it twice aloud.** The sentences are only a proposal. In your own words they sound better.

### With the real model

`node scripts/demo.mjs --local-model` shows real answers. It needs several minutes more, and the answers differ each time. So it is good for a long talk, and risky for five minutes. Results of a run: [P17-T12](P17-T12-end-to-end-resolution.md).

## If something goes wrong

| Problem | Do |
|---|---|
| The demo does not start | Show the pictures below, and tell the same story |
| No incident after three minutes | Open Prometheus, page "Alerts". Explaining how you search for a problem is a good demo, too |
| Somebody asks about a real model | "A free one is measured: 15 of 23 causes. OpenAI's models are possible, but I never paid for a test." |

## Slides, if you need them

| Slide | Content |
|---|---|
| 1 | The problem: at night, something breaks. Who finds out why? |
| 2 | The story in five steps, as in the [README](../../README.md) |
| 3 | Architecture: the diagram with the containers |
| 4 | The checkout: how money is never taken twice |
| 5 | The three agents, and what each one may not do |
| 6 | Guardrails: assume that the model has been tricked |
| 7 | Tests: frozen API, killed database, 1,000 requests per second, and the evaluation of the AI |
| 8 | What is missing, and what I would do next |

The last slide is the strongest one. It shows that you know the limits.

## Pictures

| | |
|---|---|
| ![Overview of AMS](../images/dashboard.png) | ![Incident](../images/incident.png) |
| ![Diagnosis](../images/diagnosis.png) | ![Approval](../images/approval.png) |
| ![What happened](../images/timeline.png) | ![Payment outage](../images/payment-diagnosis.png) |
