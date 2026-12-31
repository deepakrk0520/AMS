# ShopSphere + AI AMS

## 1. Project Overview

This repository is the enterprise monorepo for two related but independently
bounded systems:

- **ShopSphere** — a production-style e-commerce application (backend + frontend).
- **AI AMS (Application Management System)** — an AI-driven platform that will
  observe, analyze, and (in later phases) assist in managing ShopSphere.

**Status:** Phases 1 to 7 (foundation, ShopSphere backend, ShopSphere frontend,
infrastructure and observability, the AMS backend and frontend, and the foundation of the AI backend) are implemented. See the [ticket index](docs/tickets/README.md) and the
[API reference](docs/api/shopsphere-api.md). The AMS backend manages alerts and incidents
([README](ai/ams-api/README.md), [API](docs/api/ams-api.md)); the
[AI backend](ai/ams-agents/README.md) analyses the incidents with an OpenAI model.

## 2. ShopSphere

ShopSphere is the e-commerce application, split into a Java/Spring Boot backend
and a React/JavaScript frontend. The backend covers the product catalogue,
customers, inventory, cart, checkout, orders and simulated payments. The
frontend covers the shop, cart, checkout, orders, account and administration.

## 3. AI AMS

AI AMS is the planned AI platform that will sit alongside ShopSphere. It is
intended to provide multi-agent analysis, retrieval-augmented generation
(RAG), guardrails, human-in-the-loop approval, and automated remediation
capabilities. So far its backend exists: it turns alerts into incidents, watches
services, and offers an API for the AI. Three AI agents
collect evidence, look for the cause of each incident and propose actions. A person
approves them, and AMS can then restart a container itself. This is
[switched off by default](docs/tickets/P13-T05-remediation-tools.md).

The design patterns of both systems, with reasons, alternatives and trade-offs,
are explained in [`docs/architecture/design-patterns.md`](docs/architecture/design-patterns.md).

## 4. High-Level Architecture (Planned)

```
ShopSphere Frontend (React)
        |
        v
Spring Boot Backend --- REST APIs
        |               Domain Events
        |               Observability
        v
   AI AMS Platform (FastAPI, Multi-Agent, RAG, Guardrails,
                     Human Approval, Automated Remediation)
```

See [`docs/architecture/system-overview.md`](docs/architecture/system-overview.md)
for more detail and explicit implemented-vs-planned labeling.

## 5. Repository Structure

```
shopsphere/                    (this repository)
├── backend/
│   ├── shopsphere-api/        # Spring Boot API service
│   ├── shopsphere-common/     # Shared backend libraries (planned)
│   └── shopsphere-security/   # Auth/security module (planned)
│
├── frontend/
│   ├── shopsphere-web/        # React/Vite web shop
│   └── ams-web/               # React/Vite pages of AMS
│
├── ai/
│   ├── ams-api/                # FastAPI service: alerts, incidents, services
│   ├── ams-agents/             # AI backend: analyses incidents (agents planned)
│   └── ams-common/             # Shared AI/AMS libraries (planned)
│
├── infrastructure/
│   ├── prometheus/, grafana/   # Metrics, alerts and dashboards
│   ├── loki/, alloy/, tempo/   # Logs and traces
│   ├── jenkins/                # Local CI server
│   ├── docker/                 # Reserved
│   ├── kubernetes/             # K8s manifests (planned)
│   └── terraform/              # IaC for AWS (not deployed)
│
├── n8n/
│   └── workflows/               # Workflow automation (planned)
│
├── docs/
│   ├── architecture/            # Architecture documentation
│   ├── adr/                     # Architecture Decision Records
│   └── api/                     # API reference
│
├── scripts/                     # simulate.mjs: shoppers and failures on demand
├── tests/
│   ├── infrastructure/          # Checks that all containers work together
│   ├── load/                    # Many shoppers at once (k6)
│   ├── resilience/              # Breaks parts while people are shopping
│   └── support/                 # Shared helpers and simulated services
├── docker-compose.yml           # The complete local environment
│
├── .gitignore
├── .editorconfig
└── README.md
```

## 6. Planned Technology Stack

**Note: everything is in use except Kubernetes, which is planned. The Terraform code for AWS exists, but was never deployed.**

**Backend**
- Java 21
- Spring Boot
- Maven

**Frontend**
- React
- JavaScript
- Vite

**AI**
- Python
- FastAPI
- LangGraph
- LangChain

**Infrastructure**
- Docker
- Kubernetes
- Terraform
- AWS

## 7. Development Principles

- **Strong module boundaries.** ShopSphere (business application) and AI AMS
  (AI platform) are developed as clearly separated codebases within a shared
  repository, not intermingled.
- **Incremental, ticket-scoped delivery.** Each phase/ticket implements a
  well-defined, reviewable slice of functionality.
- **No speculative implementation.** Code is not written ahead of the ticket
  that requires it — this avoids drift between documented and actual state.
- **Documentation-first for architecture decisions.** Significant decisions
  are captured as ADRs (see `docs/adr/`).
- **Secrets never committed.** Environment-specific secrets are excluded via
  `.gitignore`; only `.env.example` templates are tracked.

## 8. Planned Implementation Phases

| Phase | Scope | Status |
|-------|-------|--------|
| P1 | ShopSphere foundation | done |
| P2 | ShopSphere Java backend business logic | implemented |
| P3 | ShopSphere React frontend | implemented |
| P4 | Infrastructure and observability | implemented |
| P5 | AMS Python / FastAPI backend | implemented |
| P6 | AMS React frontend | implemented |
| P7 | Python AI backend foundation | implemented |
| P8 | LangChain and LangGraph agentic AI | implemented |
| P9 | RAG and knowledge base | implemented |
| P10 | MCP integration | implemented |
| P11 | External integrations | implemented |
| P12 | Guardrails and human approval | implemented |
| P13 | Root cause analysis and automated remediation | implemented, off by default |
| P14 | AWS deployment and Terraform | code and documents, not deployed |
| P15 | Production hardening and security | implemented |
| P16 | Final demo, testing and documentation | planned |
| P17 | AI evaluation and continuous quality engineering | planned |
