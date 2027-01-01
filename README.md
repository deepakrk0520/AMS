# ShopSphere + AI AMS

A web shop made of microservices, and an AI system that finds out why it breaks and repairs it **after a person has agreed**.

1. The product catalogue of the shop freezes.
2. Prometheus notices it. AMS opens an incident.
3. AI agents look at logs, metrics and the database at the same time, name the cause and propose a repair.
4. A person approves it.
5. AMS restarts the service, checks the result and closes the incident.

See it on your own computer, with Docker and Node.js 24. It costs nothing, because the language model is a simulated one. A [free real one](docs/running.md#a-free-model) is possible, too:

```bash
node scripts/demo.mjs
```

## The two systems

| | ShopSphere | AI AMS |
|---|---|---|
| Job | Sells things | Watches ShopSphere, explains failures, repairs some of them |
| Backend | Nine services: Java 21, Spring Boot 3.5, Spring Cloud 2025 | Python, FastAPI, Celery |
| AI | none | LangGraph, LangChain, MCP, RAG with pgvector |
| Pages | React, JavaScript, Vite | React, JavaScript, Vite |
| Data | PostgreSQL, Redis, RabbitMQ | PostgreSQL, Redis |
| Login | Keycloak (OpenID Connect) | its own |

ShopSphere does not know AMS and works without it. Between them are Prometheus, Loki, Tempo and Grafana.

## What is worth a look

| Topic | Where |
|---|---|
| How the shop is cut into services, and what that costs | [Backend architecture](docs/architecture/backend-architecture.md), [ADR-016](docs/adr/ADR-016-microservices.md) |
| A checkout across five services that never charges twice | [ADR-005](docs/adr/ADR-005-checkout-saga.md), [ADR-006](docs/adr/ADR-006-transactional-outbox.md) |
| 32 patterns: where, why, and what they cost | [Design patterns](docs/architecture/design-patterns.md) |
| Login with Keycloak, tokens that each service checks, and a RabbitMQ login per service | [ADR-019](docs/adr/ADR-019-keycloak.md), [P19-T04](docs/tickets/P19-T04-rabbitmq-logins.md) |
| Agents in a fixed order, instead of agents that choose freely | [ADR-008](docs/adr/ADR-008-langgraph-workflow.md), [ADR-020](docs/adr/ADR-020-parallel-specialists.md) |
| Every prompt, tool call, token and cent of an investigation in one trace | [P20-T03](docs/tickets/P20-T03-ai-tracing.md) |
| Why an attacker gains little by tricking the model | [Guardrails](docs/tickets/P12-T01-guardrails-architecture.md) |
| How the AI may repair something without having any rights | [ADR-013](docs/adr/ADR-013-remediation.md) |
| Tests that break the system on purpose | [Resilience](docs/tickets/P15-T04-resilience-testing.md), [the services together](docs/tickets/P18-T12-system-tests.md) |
| How good the AI is, and how one wrong word in a prompt was found | [Results](docs/tickets/P20-T06-results.md), [root causes](docs/tickets/P17-T08-root-cause-accuracy.md), [attacks](docs/tickets/P17-T10-guardrail-evaluation.md) |
| What is missing for real customers | [Readiness review](docs/tickets/P15-T10-production-readiness.md) |

## Documentation

| Document | Content |
|---|---|
| [Running it](docs/running.md) | First start, daily work, problems and their solutions |
| [System architecture](docs/architecture/system-architecture.md) | Diagrams, ways of data, decisions |
| [Backend architecture](docs/architecture/backend-architecture.md) | The services of the shop, their events and their data |
| [AI AMS architecture](docs/architecture/ai-ams-architecture.md) | The agents and what surrounds them |
| [Design patterns](docs/architecture/design-patterns.md) | Which, where, why, and what they cost |
| [API of the shop](docs/api/shopsphere-api.md), [API of AMS](docs/api/ams-api.md) | All endpoints |
| [Tickets](docs/tickets/README.md) | One document for each of the tickets |

## The repository

```
backend                   the shop
  gateway                   the only way in
  customer-service          customers, addresses
  catalog-service           products, categories
  inventory-service         stock, reservations
  cart-service              carts
  order-service             orders, leads the checkout
  payment-service           payments, refunds
  config-service            the settings of all services
  discovery-service         where each service runs
  shopsphere-common         a library with the technology that all need
frontend/shopsphere-web   its pages
frontend/ams-web          the pages of AMS
ai/ams-api                incidents, approvals, repairs
ai/ams-agents             the agents, and the MCP server with their tools
infrastructure            Keycloak, RabbitMQ, Prometheus, Grafana, Loki, Tempo, Jenkins, Terraform
tests                     tests of the whole system: integration, load, resilience
scripts                   demo.mjs, and simulate.mjs for shoppers and failures
docs                      everything written
docker-compose.yml        the complete local system
```

Some folders of the first plan are empty: `n8n`, `infrastructure/kubernetes` and `ai/ams-common`.

## Status

| Phase | Content | Status |
|---|---|---|
| 1 to 3 | Shop: foundation, backend, pages | done |
| 4 | Infrastructure and observability | done |
| 5, 6 | AMS: backend and pages | done |
| 7 to 10 | AI: backend, agents, knowledge base, MCP | done |
| 11 | ServiceNow, chat, webhooks | done, tested with simulated partners |
| 12, 13 | Guardrails, approval, automated repair | done, repair is off by default |
| 14 | AWS with Terraform | code only, **never deployed** |
| 15 | Security, load, resilience | done |
| 16 | Demo and documentation | done |
| 17 | AI evaluation | done, with a free model on a laptop |
| 18 | Microservices for the shop | done |
| 19 | Keycloak, refresh tokens, a RabbitMQ login per service | done |
| 20 | AI: parallel agents, traces, second model, reranking | done, reranking is off by default |

**How good is the AI?** In the last complete evaluation, the free model `qwen3.5:9b` found 27 of 33 causes in invented incidents. The [details](docs/tickets/P20-T06-results.md) say what these numbers prove and what not. **Not proven:** real incidents, and OpenAI's models.
