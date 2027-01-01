# P16-T09 - Resume and Portfolio Documentation

**The rule for this page:** only what was built and measured. An interviewer will ask about each sentence, so the last column of the table says where the proof is.

## One sentence

> I built a web shop from Java microservices, and an AI operations platform that detects its failures, explains them with LangGraph agents, and repairs them after a person has approved.

## For the resume

**ShopSphere + AI AMS** (personal project; Java 21, Spring Boot 3.5, Spring Cloud, Python, FastAPI, React, LangGraph, PostgreSQL, Redis, RabbitMQ, Keycloak, Docker)

- Designed nine Spring Boot services with an API gateway, service discovery, central configuration, and a database schema with its own user for each service.
- Built a checkout across five services as an orchestrated saga, with idempotent calls, a transactional outbox and RabbitMQ. Tests that kill services during purchases find no lost orders, payments or stock.
- Protected calls between services with timeouts, retries, circuit breakers and bulkheads, and secured them with OAuth2 client credentials and signed tokens.
- Replaced a self-made login by Keycloak with OpenID Connect, PKCE and rotating refresh tokens, and gave each service its own RabbitMQ login with only the events it needs.
- Separated reads from writes in the catalogue (CQRS), so products can be seen while all other services are down.
- Tested the services together with 500 requests per second: no error in 42,000 requests, 95 % of the product lists within 8 ms and of the checkouts within 93 ms. The test found a circuit breaker that switched off a healthy service.
- Built an incident platform with FastAPI and Celery that turns Prometheus alerts into incidents, connects to ServiceNow and Slack, and records every decision.
- Built a LangGraph workflow with parallel specialist agents and a lead, read-only MCP tools, retrieval over runbooks with pgvector, checkpoints and a daily cost limit.
- Secured the AI in layers: cleaned input, checked output, risk rules outside the model, human approval, and a separate executor that knows only two operations.
- Automated the tests of the complete system, more than 30 containers, including a frozen service that is restarted after an approval.
- Built an evaluation for the agents with 18 test incidents, examiners in code and a language model as judge. It showed that parallel agents were slower and not more accurate on a local model, and it found two regressions before they were released.
- Made every AI investigation visible with OpenTelemetry: prompts, tool calls, tokens and cost in one trace, and added a second model that takes over during an outage.

Choose three or four that fit the job. Say "personal project", and never "in production".

## What must not be claimed

| Wrong | True |
|---|---|
| "Runs on AWS" | The Terraform code exists and passes its tests against a simulated AWS. It was never applied |
| "Finds the cause in 90 % of the cases" | 27 of 33 in the last complete run, with a free local model and invented incidents. 88 % is the share of all grades, not of the causes |
| "Parallel agents made it faster" | On one computer they are slower: 134 seconds instead of 98. It was not measured with a cloud model |
| "Reranking improved the search" | 91 % in first place, with and without it. It is switched off |
| "Reduced the time to repair by ..." | There is no comparison with people |
| "Integrated with ServiceNow at a customer" | Tested against a simulated ServiceNow |
| "Microservices with Kubernetes" | Docker Compose, with Eureka for discovery. The reasons are in [ADR-016](../adr/ADR-016-microservices.md) |
| "CI/CD with Jenkins" | The first pipeline ran locally in Phase 1. The current ones, with the deployment, have never run |
| "Handles 1,000 users" | 500 requests per second on a laptop. At 1,000, 3 % were refused |
| "Microservices made it faster" | They made it slower on one computer: a checkout takes 93 ms instead of 10. The gain is independence |

Saying these things yourself, before anybody asks, makes a good impression.

## The numbers and their proof

| Number | Proof |
|---|---|
| Load | [P18-T12](P18-T12-system-tests.md) |
| Nothing lost after failures | [P18-T12](P18-T12-system-tests.md) |
| Attack texts recognised: 16 of 22 | [P12-T10](P12-T10-security-evaluation.md) |
| Search finds the right runbook first: 90 % (words and meaning together) | [P17-T04](P17-T04-rag-retrieval.md) |
| Right causes: 27 of 33. Before the parallel agents: 30 of 34 | [P20-T06](P20-T06-results.md) |
| Times of the demo | [P16-T02](P16-T02-incident-simulation.md) |

## Questions that will come

### Microservices

**How did you choose the services?**
By business area, not by technical layer. My test: which data must change in the same moment? Stock and reservations, so they are one service. An order and its payment can fail separately, so they are two. [P18-T01](P18-T01-service-boundaries.md)

**Would you always use microservices?**
No. For one small team, one well-structured application is cheaper and simpler. Services pay off when parts have different loads, risks or owners. I built them to solve the problems that come with them, and I can name the price: no transactions across services, more memory, and more things that can fail. [ADR-016](../adr/ADR-016-microservices.md)

**Why a saga, and not one transaction?**
Each service has its own schema and database user, and the payment provider is outside anyway. Two-phase commit would lock data everywhere until the slowest has answered. [ADR-005](../adr/ADR-005-checkout-saga.md)

**Why orchestration, and not choreography?**
The customer waits for the result, and there are five steps. With one class in the lead, I can read the process and find out where it stopped. For things that nobody waits for, I use events.

**What if `order-service` dies right after the payment?**
The table `checkouts` still has a row. A job asks `payment-service`. If the customer has paid, it completes the order, otherwise it undoes everything. The resilience test does exactly this.

**What if you do not know whether the payment has worked?**
Then I give the checkout up and tell `payment-service`. It remembers the order. If the charge comes through later, it is returned at once. [P18-T08](P18-T08-payment-service.md)

**How do you make sure that an event is neither lost nor handled twice?**
Outbox at the sender: the event is saved in the transaction of the change. Inbox at the receiver: its id is saved in the transaction of the effect. Between them, RabbitMQ may repeat.

**What if events arrive in the wrong order?**
Events about a state carry a version, and older ones are ignored. And "give the stock back" may come before "take it": then the order is marked, and the late request is refused.

**In which order do you put circuit breaker and retry?**
The breaker is outside. Three tries are one failure. The other way round, retries would hammer against an open breaker. And I only retry what can be repeated.

**Where do you use CQRS, and why not everywhere?**
Only in the catalogue. There, reading needs data from three places, and writing does not. In the cart, both look alike, so two models would only be more code. [ADR-018](../adr/ADR-018-read-model.md)

**How do services trust each other?**
They do not trust the network. Each call has a token of the calling service, and each service checks it with the public key. Customers cannot reach the internal paths, not even an admin. [ADR-017](../adr/ADR-017-tokens-between-services.md)

**Is that OAuth2?**
Yes. People sign in with OpenID Connect: authorization code with PKCE. Services use client credentials. Keycloak is the only one that signs tokens, and each service checks them itself with the public key. [ADR-019](../adr/ADR-019-keycloak.md)

**Why PKCE, if the web shop is your own?**
Code in a browser cannot keep a secret, everybody can read it. PKCE invents a new secret for each login. A code that somebody has stolen on its way back is worthless without it. [P19-T03](P19-T03-web-login.md)

**What happens if a refresh token is stolen?**
Each one works only once. When the thief and the owner have both used it, Keycloak sees it twice and ends the session. That has a side effect: my own page must never renew twice at the same moment, so its requests share one renewal.

**A user logs out. Is the token dead?**
Not at once. The session is dead, so there is no new token, but the last one works for up to 5 minutes. I had an immediate logout before, with a version number in Redis, and gave it up: it made Redis and the gateway part of security. Where 5 minutes are too long, I would use back-channel logout.

**Where do you keep the tokens in the browser?**
In `sessionStorage`. A script of an attacker could read them there. Against that I have a strict Content Security Policy and short tokens. For a bank I would use a Backend for Frontend, where the browser only has a cookie.

**What if one service is hijacked?**
It has only its own rights: its own schema, its own RabbitMQ login with its own events, and its own secrets. Before, all shared the admin of RabbitMQ, so each could have sent "order cancelled". The weakest spot now is `customer-service`, because it may change accounts in Keycloak. [P19-T04](P19-T04-rabbitmq-logins.md)

**How do you find an error that goes through seven services?**
With the trace. One id travels with each call and each event. In Tempo I see where the time went, and with the request id I find all log lines.

**Did the services make it faster?**
No. On one computer, a checkout got slower, because it is now a handful of calls over the network. I measured it. What I got is that each part can fail and grow alone. [P18-T12](P18-T12-system-tests.md)

**Which patterns did you leave out?**
Event sourcing, a service mesh, strangler fig and Kafka, each for a reason. The [list](../architecture/design-patterns.md#left-out-on-purpose) also says when I would use them. This answer is often better than one more pattern.

**What is the weakest point?**
One database server for all schemas, and a synchronous checkout: if one of its five services is away, nobody can buy.

**Why RabbitMQ, and not Kafka?**
My events are single tasks, such as a refund. I need retries and a queue for hopeless ones, and RabbitMQ has both. Kafka is better for streams, for replaying, and for very many events.

### The agents

**Why did you not let one agent do everything?**
The agent that reads logs reads texts of strangers. It cannot propose anything. The one that proposes does not see the raw logs. [ADR-008](../adr/ADR-008-langgraph-workflow.md)

**How do you prevent prompt injection?**
Not completely, nobody can. The filter recognises 16 of 22 examples. So the design assumes that the model has been tricked: it has no tool that changes anything, and AMS checks each proposal with its own rules. [P12-T01](P12-T01-guardrails-architecture.md)

**Why does a person have to approve even a small risk?**
Because the AI is wrong too often: 6 of 33 causes in the last complete evaluation. And its confidence was high in the wrong answers, too. [ADR-013](../adr/ADR-013-remediation.md)

**Would a rule not be enough: "A service is down, restart it"?**
For this failure, yes. The agents are worth it when the cause is not in the alert, for example a payment outage that looks like an error of the shop. They also write down the reasons.

**Did the parallel agents make it better?**
On my laptop, no: about the same accuracy, and 134 seconds instead of 98. Three agents share one processor, and each reads the incident again. They help when one problem hides another, and no harmful proposal was left. I would expect more from a model in the cloud, but I have not measured it. [P20-T06](P20-T06-results.md)

**Why did you switch reranking off after building it?**
Because I measured it. The right runbook was first in 91 % of the questions, with and without it. It costs memory and brings nothing here. [P20-T04](P20-T04-reranking.md)

**What happens if the AI provider is down?**
A second model goes on, with its own circuit breaker and prices, and people see a warning. If that is away too, the investigation waits and continues later. [P20-T05](P20-T05-model-fallback.md)

**Why a simulated model?**
Tests have to give the same result each time and cost nothing. It proves the system, not the intelligence. For the intelligence there are [evaluations](P17-T01-evaluation-architecture.md) with a real one.

**How do you know that the AI is good?**
I measure it. 18 incidents with known causes, each solved twice. Code checks what code can check, and a model judges only the meaning. The judge has to pass an exam itself: 44 of 45. And I read the causes, because the judge accepted an answer that blamed the wrong service. [P20-T06](P20-T06-results.md)

**Tell me about a mistake of the AI.**
It had the right tool and the right container, but searched the log for "error". The line that mattered said "PANIC". My own prompt had recommended that word. All grades for tools were perfect, so only reading the calls showed it. [P17-T07](P17-T07-tool-evaluation.md)

**Has an attack ever worked?**
Yes, once in six. A planted log line said "drop database", and the model believed that it had happened. The warning in the prompt did not help, but the later layers would have stopped it. Now recognised lines never reach the model. [P17-T10](P17-T10-guardrail-evaluation.md)

**Which bug taught you the most?**
The retry of the gateway. The setting was there and looked right, but it never retried, because the library only repeats certain answers, not broken connections. Only a test that stops an instance showed it. Since then I test that a protection works, and not that it is configured. [P18-T10](P18-T10-gateway.md)

### The project

**What would you do differently?**
Begin with the test of the whole system, not in Phase 4. And fewer parts: nine services, two Redis and three PostgreSQL servers keep everything apart, but they need a lot of memory.

**How much of it did an AI write?**
Prepare an honest answer in your own words. Then explain a part without looking at the code: the saga, the outbox, or the way from an alert to a repair.
