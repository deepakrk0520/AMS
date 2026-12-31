# System Architecture

Two systems in one repository. The rule behind everything:

> **ShopSphere runs the business. AI AMS operates around it.** The shop does not know AMS. If AMS is away, the shop goes on selling.

## Context: who uses what?

```mermaid
flowchart LR
  customer([Customer]) --> shop[ShopSphere<br/>web shop]
  operator([Operator]) --> ams[AI AMS<br/>incidents, diagnosis, repair]
  shop -- metrics, logs, traces --> ams
  ams -- restart or resize, after approval --> shop
  ams -- evidence without personal data --> openai[OpenAI]
  ams <-- tickets --> sn[ServiceNow]
  ams -- messages --> chat[Slack or Teams]
```

ServiceNow, the chat and OpenAI are optional. Instead of OpenAI, a free model on the same computer can do the work, and then no text leaves it ([how](../running.md#a-free-model)). Without any model, AMS still manages incidents, but nobody investigates them.

## Containers: what runs?

```mermaid
flowchart TB
  subgraph Shop
    web[web<br/>React, nginx] --> api[api<br/>Spring Boot]
    api --> pg[(postgres)]
    api --> redis[(redis)]
    api <--> mq[[rabbitmq]]
  end
  subgraph Telemetry
    prom[prometheus] --> am[alertmanager]
    alloy[alloy] --> loki[loki]
    tempo[tempo]
    grafana[grafana] --> prom & loki & tempo
  end
  subgraph AMS
    amsweb[ams-web<br/>React, nginx] --> amsapi[ams-api<br/>FastAPI]
    amsapi --> amspg[(ams-postgres)]
    worker[ams-worker<br/>Celery] --> amspg
    worker --> amsredis[(ams-redis)]
    worker --> executor[ams-executor]
  end
  subgraph AI
    ai[ams-ai<br/>LangGraph agents] --> mcp[ams-mcp<br/>MCP server, only reads]
    ai --> aipg[(ams-ai-postgres<br/>pgvector)]
  end
  prom -- reads metrics --> api
  api -- traces --> tempo
  am -- alerts --> amsapi
  ai -- reads incidents, stores analyses --> amsapi
  mcp --> prom & loki
  mcp -- views without personal data --> pg
  executor -- restart, CPU limit --> api
```

| Program | Job | Technology |
|---|---|---|
| `web`, `ams-web` | Pages, and passing API calls on | React, Vite, nginx |
| `api` | Everything about selling | Java 21, Spring Boot 3.5 |
| `ams-api` | Incidents, approvals, audit log | Python, FastAPI, SQLAlchemy |
| `ams-worker` | Health checks, tickets, messages, repairs | Celery |
| `ams-executor` | The only program that may change a container | FastAPI, very small |
| `ams-ai` | The agents | LangGraph, LangChain, OpenAI |
| `ams-mcp` | Tools for the agents, which can only read | MCP |

## The way of an incident

```mermaid
sequenceDiagram
  participant S as Shop API
  participant P as Prometheus
  participant A as AMS
  participant G as Agents
  participant H as Person
  participant E as Executor
  S-xP: does not answer
  P->>A: alert (after 1 minute)
  A->>A: opens an incident
  G->>A: is there something new?
  G->>G: collect evidence, find the cause, plan
  G->>A: analysis and proposed action
  A->>A: own rules decide about the risk
  H->>A: approves
  A->>E: restart
  E->>S: restarts the container
  P->>A: the alert has ended
  A->>A: checks the result, closes the incident
```

## How the parts talk

| From, to | How | Why this way |
|---|---|---|
| Browser, API | REST | Somebody waits for the answer |
| Inside the shop, for work that can wait (refunds) | RabbitMQ, with an outbox | The refund survives an outage of either side |
| Shop, AMS | Only telemetry: metrics, logs, traces | The shop needs no code for AMS. Any other application could be watched the same way |
| Agents, tools | MCP | One place with rights, limits and a log |
| AMS, agents | The agents ask AMS | AMS works without them, and does not need to know them |

[ADR-002](../adr/ADR-002-event-driven-architecture.md) planned events over RabbitMQ from the shop to AMS. That was not needed: alerts and telemetry already say everything.

## Who owns which data?

| Database | Owner | Who else reads it |
|---|---|---|
| `postgres` | `api` | `ams-mcp`, with its own user, only through views without personal data |
| `ams-postgres` | `ams-api`, `ams-worker` | nobody. The agents use the API |
| `ams-ai-postgres` | `ams-ai` | nobody |

Nobody writes into the database of somebody else.

## Zones of trust

| Zone | Trusted? | Consequence |
|---|---|---|
| Browser | no | The API checks everything again |
| Text in logs, alerts and comments | no | May contain orders to the model |
| Language model | no | Can only read and propose |
| AI backend | a little | AMS applies its own rules to each proposal |
| AMS | yes, but limited | Can repair only what the executor allows |
| Executor | yes | Knows two operations and a fixed list of containers |

More: [Guardrails](../tickets/P12-T01-guardrails-architecture.md), [ADR-013](../adr/ADR-013-remediation.md)

## Quality goals

| Goal | How | Proof |
|---|---|---|
| No lost orders or payments | Saga, idempotency key, outbox | [Resilience tests](../tickets/P15-T04-resilience-testing.md) |
| Fast | Indexes, cache | [Load tests](../tickets/P15-T03-load-testing.md) |
| Failures are noticed | Alerts, runbooks, agents | [Integration tests](../tickets/P16-T01-integration-testing.md) |
| The AI does no harm | Five layers of guardrails, approval, audit log | [Security evaluation](../tickets/P12-T10-security-evaluation.md) |
| Can be changed | Clear modules, ports and adapters, tests | [Design patterns](design-patterns.md) |

## The decisions

| ADR | Decision |
|---|---|
| [001](../adr/ADR-001-monorepo.md) | One repository for both systems |
| [002](../adr/ADR-002-event-driven-architecture.md) | Events instead of direct calls |
| [003](../adr/ADR-003-ai-ams-separation.md) | AMS is separate from the shop |
| [004](../adr/ADR-004-api-versioning.md) | The version of the API is in the path |
| [005](../adr/ADR-005-checkout-saga.md) | The checkout is a saga |
| [006](../adr/ADR-006-transactional-outbox.md) | Transactional outbox |
| [007](../adr/ADR-007-ports-and-adapters-ai.md) | Ports and adapters in the AI backend |
| [008](../adr/ADR-008-langgraph-workflow.md) | A fixed graph, not agents that choose freely |
| [009](../adr/ADR-009-rag-pgvector.md) | Knowledge in PostgreSQL with pgvector |
| [010](../adr/ADR-010-mcp.md) | Tools behind MCP |
| [011](../adr/ADR-011-external-integrations.md) | ServiceNow and others through a delivery table |
| [012](../adr/ADR-012-guardrails.md) | Rules in code, not in the prompt |
| [013](../adr/ADR-013-remediation.md) | Repairs through a separate executor |
| [014](../adr/ADR-014-aws.md) | ECS Fargate on AWS |

## Where it runs

On one computer with Docker Compose. The [Terraform code for AWS](../tickets/P14-T01-aws-architecture.md) exists, but was never deployed.

## More

[AI AMS](ai-ams-architecture.md), [backend of the shop](backend-architecture.md), [observability](observability.md), [readiness for production](../tickets/P15-T10-production-readiness.md)
