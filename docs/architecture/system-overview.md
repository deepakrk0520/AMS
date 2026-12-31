# System Overview

**Status: planning document. This describes intended, future architecture.
No components described below are implemented as of P1-T01.**

## Purpose

This document gives a high-level view of how ShopSphere (the e-commerce
application) and AI AMS (the AI management platform) are intended to relate
to one another. It is intentionally high-level — detailed component design
is out of scope for this ticket and will be produced in later architecture
tickets.

## High-Level Diagram (Planned)

```
                        ShopSphere
                            |
                            v
                 Spring Boot Backend  [planned]
                            |
            +---------------+---------------+
            |               |               |
            v               v               v
       REST APIs      Domain Events   Observability
       [planned]        [planned]       [planned]
            |
            v
                    AI AMS Platform  [planned]
                            |
        +-------------------+--------------------+
        |          |            |         |       |
        v          v            v         v       v
    FastAPI   Multi-Agent      RAG   Guardrails  Human
   [planned]    System      [planned] [planned] Approval
              [planned]                        [planned]
                                                    |
                                                    v
                                          Automated Remediation
                                                [planned]
```

## Component Descriptions

### ShopSphere Backend — Spring Boot (Implemented, Phases P1 and P2)
Exposes REST APIs for the e-commerce domain (products, customers, inventory,
cart, checkout, orders, simulated payments), with metrics and logging. See the
[API reference](../api/shopsphere-api.md). Domain events for AI AMS over
RabbitMQ are still planned.

### ShopSphere Frontend — React (Implemented, Phases P1 and P3)
A React/Vite single-page application on top of the ShopSphere backend's REST
APIs: shop, cart, checkout, orders, account and administration.

### Observability (Implemented, Phases P1 and P4)
Prometheus (metrics and alerts), Loki (logs), Tempo (traces) and Grafana
(dashboards). AI AMS reads the first three through their HTTP APIs. See
[observability.md](observability.md).

### AI AMS — FastAPI Service (Implemented, Phase P5)
Receives alerts, manages incidents and services, and is the entry point for the
later AI backend. See the [API overview](../api/ams-api.md).

### AI AMS — React Frontend (Implemented, Phase P6)
A separate React application for operators: incidents, services, AI diagnosis,
approvals and audit log. See its [README](../../frontend/ams-web/README.md).

### AI AMS — AI Backend (Implemented, Phase P7)
A separate service that asks an OpenAI model for the cause of each new incident
and stores the analysis in AMS. See its [README](../../ai/ams-agents/README.md).

### AI AMS — Multi-Agent System (Implemented, Phase P8)
Three agents collect evidence, find the cause and plan the solution, as a
LangGraph workflow. See the [workflow](../tickets/P8-T03-investigation-workflow.md).

### AI AMS — RAG (Implemented, Phase P9)
The agents search runbooks and finished incidents, by words and by meaning. See
the [pipeline](../tickets/P9-T07-rag-pipeline.md).

### AI AMS — Guardrails and Human Approval (Implemented, Phase P12)
Checks around the agents and rules in AMS decide what an agent may read,
propose and never do. A person approves each action. See the
[architecture](../tickets/P12-T01-guardrails-architecture.md).

### AI AMS — Automated Remediation (Implemented, Phase P13)
Carries out approved actions through a small separate program, checks whether
they have helped, and takes them back if not. Switched off by default. See the
[workflow](../tickets/P13-T04-workflow.md).

### Deployment on AWS (Code only, Phase P14)
Terraform code for ECS, RDS, ElastiCache and Amazon MQ. Not deployed. See the
[architecture](../tickets/P14-T01-aws-architecture.md).

### Quality and Security Tests (Implemented, Phase P15)
Load, resilience, security and AI evaluation. See the
[readiness review](../tickets/P15-T10-production-readiness.md).

## Boundaries

ShopSphere and AI AMS are designed as two independently deployable systems
that communicate over well-defined interfaces (REST APIs, domain events).
They are co-located in one repository for coordinated development, not
tightly coupled at the code level. See
[`docs/adr/ADR-001-monorepo.md`](../adr/ADR-001-monorepo.md) for the
reasoning behind the monorepo structure and how boundaries are maintained.

## Out of Scope for This Document

- Detailed API contracts
- Data models / database schema
- Deployment topology
- Security architecture details
- Agent orchestration design

These will be addressed in dedicated architecture and design tickets in
later phases.
