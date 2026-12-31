# P16-T09 - Resume and Portfolio Documentation

**The rule for this page:** only what was built and measured. An interviewer will ask about each sentence, so the last column of the table says where the proof is.

## One sentence

> I built a web shop with Spring Boot and React, and an AI operations platform that detects its failures, explains them with LangGraph agents, and repairs them after a person has approved.

## For the resume

**ShopSphere + AI AMS** (personal project; Java 21, Spring Boot, Python, FastAPI, React, LangGraph, PostgreSQL, Redis, RabbitMQ, Docker)

- Designed a checkout as a saga with idempotency keys and a transactional outbox. Tests that kill the API during purchases find no lost orders, payments or refunds.
- Raised the load that the API handles with 2 CPUs: at 1,000 requests per second, 95 % of the product lists answered within 386 ms instead of 1,050 ms, without a single error in 81,000 requests.
- Built an incident platform with FastAPI and Celery that turns Prometheus alerts into incidents, connects to ServiceNow and Slack, and records every decision.
- Built a workflow of three LangGraph agents with read-only MCP tools, retrieval over runbooks with pgvector, checkpoints and a daily cost limit.
- Secured the AI in layers: cleaned input, checked output, risk rules outside the model, human approval, and a separate executor that knows only two operations.
- Automated the tests of the complete system, 24 containers, including a frozen API that is restarted after an approval.

Choose three or four that fit the job. Say "personal project", and never "in production".

## What must not be claimed

| Wrong | True |
|---|---|
| "Runs on AWS" | The Terraform code exists and passes its tests against a simulated AWS. It was never applied |
| "Finds the cause in 90 % of the cases" | Never measured. The model in the tests is simulated |
| "Reduced the time to repair by ..." | There is no comparison with people |
| "Integrated with ServiceNow at a customer" | Tested against a simulated ServiceNow |
| "CI/CD with Jenkins" | The first pipeline ran locally in Phase 1. The current ones, with the deployment, have never run |
| "Handles 1,000 users" | 500 requests per second within all goals, on a laptop |

Saying these things yourself, before anybody asks, makes a good impression.

## The numbers and their proof

| Number | Proof |
|---|---|
| Load | [P15-T03](P15-T03-load-testing.md) |
| Nothing lost after failures | [P15-T04](P15-T04-resilience-testing.md) |
| Attack texts recognised: 16 of 22 | [P12-T10](P12-T10-security-evaluation.md) |
| Search finds the right runbook first: 81 % | [P15-T06](P15-T06-ai-response-quality.md) |
| Times of the demo | [P16-T02](P16-T02-incident-simulation.md) |

## Questions that will come

**Why a saga, and not one transaction?**
The payment provider is not part of our database. A transaction around the call would hold a connection during a slow answer, and could still not take the money back. [ADR-005](../adr/ADR-005-checkout-saga.md)

**What if the API dies right after the payment?**
The order is still `PENDING`. A job asks the provider with the same key, and confirms or cancels it. The resilience test does exactly this.

**Why RabbitMQ, if you already have PostgreSQL?**
For refunds, a table alone would be enough at this size. RabbitMQ adds retries, a queue for hopeless messages, and more than one receiver. The price is one more system. Saying that is better than defending it.

**Why did you not let one agent do everything?**
The agent that reads logs reads texts of strangers. It cannot propose anything. The one that proposes does not see the raw logs. [ADR-008](../adr/ADR-008-langgraph-workflow.md)

**How do you prevent prompt injection?**
Not completely, nobody can. The filter recognises 16 of 22 examples. So the design assumes that the model has been tricked: it has no tool that changes anything, and AMS checks each proposal with its own rules. [P12-T01](P12-T01-guardrails-architecture.md)

**Why does a person have to approve even a small risk?**
Because nobody has measured how often a real model is right. With good numbers, small risks could run by themselves. [ADR-013](../adr/ADR-013-remediation.md)

**Would a rule not be enough: "API is down, restart it"?**
For this failure, yes. The agents are worth it when the cause is not in the alert, for example a payment outage that looks like an error of the shop. They also write down the reasons.

**Why a simulated model?**
Tests have to give the same result each time and cost nothing. It proves the system, not the intelligence. For the intelligence there are [evaluations](P15-T06-ai-response-quality.md), which need a real model.

**Which bug taught you the most?**
The one from the resilience test: with the database away, the API answered 401 instead of 500, and every customer would have been logged out. All tests of single parts were green. [P15-T04](P15-T04-resilience-testing.md)

**What would you do differently?**
Begin with the test of the whole system, not in Phase 4. And fewer parts: two Redis and three PostgreSQL servers keep the systems apart, but they need a lot of memory.

**How much of it did an AI write?**
Prepare an honest answer in your own words. Then explain a part without looking at the code: the checkout, the outbox, or the way from an alert to a repair.
