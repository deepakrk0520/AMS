# P16-T08 - Project Demo and Presentation

## Preparation

| When | What |
|---|---|
| The day before | `node scripts/demo.mjs --auto`. It builds the images and shows that everything works |
| 10 minutes before | `node scripts/demo.mjs`, wait for the menu, log in to AMS in the browser |
| | Close programs that need much memory. Have the [pictures](../images) at hand, in case something goes wrong |

## Draft: five minutes

The failure needs about four minutes from beginning to end. So **start it first, and explain while you wait.**

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the shop. Choose `1` in the menu | "This is a web shop. I have just frozen its API. The process still exists, so Docker does not notice anything." |
| 0:20 | Show the diagram in the [architecture](../architecture/system-architecture.md) | "The shop knows nothing about the second system. AMS only sees what the monitoring sees." |
| 1:00 | Point at the agents in the diagram | "Three agents in a fixed order. The one that reads logs cannot propose anything, because logs contain texts of strangers." |
| 1:45 | Open the incident | "Prometheus waited one minute, so that a hiccup wakes nobody. Now there is an incident." |
| 2:45 | Open the diagnosis | "The evidence is real, from this moment. The sentences are prepared: the demo uses a simulated model, so it is free and always the same." |
| 3:15 | Open the action | "The risk comes from rules, not from the AI. This sentence says what will happen, and AMS wrote it." |
| 3:30 | Click "Approve and run" | "A separate small program restarts the container. It knows two operations, and no database is on its list." |
| 3:45 | Show the table of the [resilience tests](P15-T04-resilience-testing.md) | "While it works: I also break parts during purchases, and check that no order and no payment is lost." |
| 5:00 | Show the resolved incident | "AMS does not believe that a restart helps. It checked that the alerts have ended." |

This is a draft. The final script comes after Phase 17.

## If something goes wrong

| Problem | Do |
|---|---|
| The demo does not start | Show the pictures below, and tell the same story |
| No incident after three minutes | Open Prometheus, page "Alerts". Explaining how you search for a problem is a good demo, too |
| Somebody asks about a real model | "It is prepared, but not measured yet." |

## Slides, if you need them

| Slide | Content |
|---|---|
| 1 | The problem: at night, something breaks. Who finds out why? |
| 2 | The story in five steps, as in the [README](../../README.md) |
| 3 | Architecture: the diagram with the containers |
| 4 | The checkout: how money is never taken twice |
| 5 | The three agents, and what each one may not do |
| 6 | Guardrails: assume that the model has been tricked |
| 7 | Tests: frozen API, killed database, 1,000 requests per second |
| 8 | What is missing, and what I would do next |

The last slide is the strongest one. It shows that you know the limits.

## Pictures

| | |
|---|---|
| ![Overview of AMS](../images/dashboard.png) | ![Incident](../images/incident.png) |
| ![Diagnosis](../images/diagnosis.png) | ![Approval](../images/approval.png) |
| ![What happened](../images/timeline.png) | ![Payment outage](../images/payment-diagnosis.png) |
