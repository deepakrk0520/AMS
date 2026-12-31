# ShopSphere + AI AMS

A web shop, and an AI system that finds out why it breaks and repairs it **after a person has agreed**.

1. The API of the shop freezes.
2. Prometheus notices it. AMS opens an incident.
3. Three AI agents collect evidence, name the cause and propose a repair.
4. A person approves it.
5. AMS restarts the API, checks the result and closes the incident.

See it on your own computer, with Docker and Node.js 24. It costs nothing, because the language model is a simulated one:

```bash
node scripts/demo.mjs
```

## The two systems

| | ShopSphere | AI AMS |
|---|---|---|
| Job | Sells things | Watches ShopSphere, explains failures, repairs some of them |
| Backend | Java 21, Spring Boot 3.5 | Python, FastAPI, Celery |
| AI | none | LangGraph, LangChain, MCP, RAG with pgvector |
| Pages | React, JavaScript, Vite | React, JavaScript, Vite |
| Data | PostgreSQL, Redis, RabbitMQ | PostgreSQL, Redis |

ShopSphere does not know AMS and works without it. Between them are Prometheus, Loki, Tempo and Grafana.

## What is worth a look

| Topic | Where |
|---|---|
| A checkout that never charges twice | [ADR-005](docs/adr/ADR-005-checkout-saga.md), [ADR-006](docs/adr/ADR-006-transactional-outbox.md) |
| Agents in a fixed order, instead of agents that choose freely | [ADR-008](docs/adr/ADR-008-langgraph-workflow.md) |
| Why an attacker gains little by tricking the model | [Guardrails](docs/tickets/P12-T01-guardrails-architecture.md) |
| How the AI may repair something without having any rights | [ADR-013](docs/adr/ADR-013-remediation.md) |
| Tests that break the system on purpose | [Resilience](docs/tickets/P15-T04-resilience-testing.md), [load](docs/tickets/P15-T03-load-testing.md) |
| What is missing for real customers | [Readiness review](docs/tickets/P15-T10-production-readiness.md) |

## Documentation

| Document | Content |
|---|---|
| [Running it](docs/running.md) | First start, daily work, problems and their solutions |
| [System architecture](docs/architecture/system-architecture.md) | Diagrams, ways of data, decisions |
| [AI AMS architecture](docs/architecture/ai-ams-architecture.md) | The agents and what surrounds them |
| [Design patterns](docs/architecture/design-patterns.md) | Which, where, why, and what they cost |
| [API of the shop](docs/api/shopsphere-api.md), [API of AMS](docs/api/ams-api.md) | All endpoints |
| [Tickets](docs/tickets/README.md) | One document for each of the tickets |

## The repository

```
backend/shopsphere-api    the shop
frontend/shopsphere-web   its pages
frontend/ams-web          the pages of AMS
ai/ams-api                incidents, approvals, repairs
ai/ams-agents             the agents, and the MCP server with their tools
infrastructure            Prometheus, Grafana, Loki, Tempo, Jenkins, Terraform
tests                     tests of the whole system: integration, load, resilience
scripts                   demo.mjs, and simulate.mjs for shoppers and failures
docs                      everything written
docker-compose.yml        the complete local system
```

Some folders of the first plan are empty: `n8n`, `infrastructure/docker`, `infrastructure/kubernetes`, `ai/ams-common`, `backend/shopsphere-common` and `backend/shopsphere-security`.

## Status

| Phase | Content | Status |
|---|---|---|
| 1 to 3 | Shop: foundation, backend, pages | done |
| 4 | Infrastructure and observability | done |
| 5, 6 | AMS: backend and pages | done |
| 7 to 10 | AI: backend, agents, knowledge base, MCP | done, tested with a simulated model |
| 11 | ServiceNow, chat, webhooks | done, tested with simulated partners |
| 12, 13 | Guardrails, approval, automated repair | done, repair is off by default |
| 14 | AWS with Terraform | code only, **never deployed** |
| 15 | Security, load, resilience | done |
| 16 | Demo and documentation | done |
| 17 | AI evaluation | planned |

**Not proven:** no real language model has been asked so far, so nothing is known about the quality of real diagnoses.
