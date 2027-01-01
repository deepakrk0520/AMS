# Ticket Documentation

One document per completed ticket: what was delivered, key decisions, how
to verify it, and what was deliberately left out.

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P1-T01 | Enterprise Repository & Project Skeleton | `bf8f2cc` | [P1-T01](P1-T01-repository-skeleton.md) |
| P1-T02 | Architecture & Engineering Standards | `e391ba3` | [P1-T02](P1-T02-architecture-standards.md) |
| P1-T03 | Docker Local Infrastructure Foundation | `d2dc346` | [P1-T03](P1-T03-docker-infrastructure.md) |
| P1-T04 | PostgreSQL + Flyway Database Foundation | `8718e11` | [P1-T04](P1-T04-postgresql-flyway.md) |
| P1-T05 | Spring Boot Core | `c38e1d5` | [P1-T05](P1-T05-spring-boot-core.md) |
| P1-T06 | Security (Spring Security + JWT) | `b0ada66`, `146e578` | [P1-T06](P1-T06-security.md) |
| P1-T07 | React Frontend Foundation | `ea28d71` | [P1-T07](P1-T07-react-frontend.md) |
| P1-T08 | Redis Integration | `f8585d2` | [P1-T08](P1-T08-redis-integration.md) |
| P1-T09 | Observability | `4c93372` | [P1-T09](P1-T09-observability.md) |
| P1-T10 | Jenkins CI Pipeline | `e26f947` | [P1-T10](P1-T10-jenkins-ci.md) |

Phase 1 complete.

## Phase 2 - Java backend business logic

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P2-T01 | Product and Category Management | `7f1cb96` | [P2-T01](P2-T01-product-category.md) |
| P2-T02 | Customer Management | `7f1cb96` | [P2-T02](P2-T02-customer-management.md) |
| P2-T03 | Inventory Management | `7f1cb96` | [P2-T03](P2-T03-inventory-management.md) |
| P2-T04 | Shopping Cart | `7f1cb96` | [P2-T04](P2-T04-shopping-cart.md) |
| P2-T05 | Order Management | `7f1cb96` | [P2-T05](P2-T05-order-management.md) |
| P2-T06 | Checkout Workflow | `7f1cb96` | [P2-T06](P2-T06-checkout-workflow.md) |
| P2-T07 | Payment Integration and Simulation | `7f1cb96` | [P2-T07](P2-T07-payment-simulation.md) |
| P2-T08 | Business Validations and Exception Handling | `7f1cb96` | [P2-T08](P2-T08-validation-exceptions.md) |
| P2-T09 | Backend Integration and API Testing | `7f1cb96` | [P2-T09](P2-T09-integration-testing.md) |

Phase 2 implemented. All endpoints: [`docs/api/shopsphere-api.md`](../api/shopsphere-api.md).

## Phase 3 - React frontend

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P3-T01 | Application Layout and Navigation | `81a35bf` | [P3-T01](P3-T01-layout-navigation.md) |
| P3-T02 | Authentication Screens | `81a35bf` | [P3-T02](P3-T02-authentication-screens.md) |
| P3-T03 | Product Catalogue and Search | `81a35bf` | [P3-T03](P3-T03-catalogue-search.md) |
| P3-T04 | Product Details | `81a35bf` | [P3-T04](P3-T04-product-details.md) |
| P3-T05 | Shopping Cart UI | `81a35bf` | [P3-T05](P3-T05-shopping-cart-ui.md) |
| P3-T06 | Checkout and Payment UI | `81a35bf` | [P3-T06](P3-T06-checkout-payment-ui.md) |
| P3-T07 | Order History and Tracking | `81a35bf` | [P3-T07](P3-T07-order-history-tracking.md) |
| P3-T08 | Admin Product and Inventory Screens | `81a35bf` | [P3-T08](P3-T08-admin-screens.md) |
| P3-T09 | Frontend Integration and Testing | `81a35bf` | [P3-T09](P3-T09-frontend-testing.md) |

Phase 3 implemented. New to React? Start with the
[React guide](../../frontend/shopsphere-web/docs/react-guide.md).

## Phase 4 - Infrastructure and observability

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P4-T01 | Consolidated Docker Compose Environment | `afba04e` | [P4-T01](P4-T01-docker-compose.md) |
| P4-T02 | Centralized Application Logging | `afba04e` | [P4-T02](P4-T02-centralized-logging.md) |
| P4-T03 | Prometheus Metrics Integration | `afba04e` | [P4-T03](P4-T03-prometheus-metrics.md) |
| P4-T04 | Grafana Dashboards | `afba04e` | [P4-T04](P4-T04-grafana-dashboards.md) |
| P4-T05 | Distributed Tracing | `afba04e` | [P4-T05](P4-T05-distributed-tracing.md) |
| P4-T06 | Application Performance Monitoring | `afba04e` | [P4-T06](P4-T06-performance-monitoring.md) |
| P4-T07 | Failure Simulation and Telemetry Generation | `afba04e` | [P4-T07](P4-T07-failure-simulation.md) |
| P4-T08 | Infrastructure Integration Testing | `afba04e` | [P4-T08](P4-T08-infrastructure-testing.md) |

Phase 4 implemented. Start with P4-T01, then try the failures in P4-T07.

## Phase 5 - AMS Python / FastAPI backend

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P5-T01 | Python Project Setup and FastAPI Foundation | `66141df` | [P5-T01](P5-T01-fastapi-foundation.md) |
| P5-T02 | PostgreSQL Integration and Database Migrations | `66141df` | [P5-T02](P5-T02-database-migrations.md) |
| P5-T03 | User Authentication and Authorization | `66141df` | [P5-T03](P5-T03-authentication.md) |
| P5-T04 | Incident Management APIs and Business Logic | `66141df` | [P5-T04](P5-T04-incident-management.md) |
| P5-T05 | Service and Monitoring Management APIs | `66141df` | [P5-T05](P5-T05-service-monitoring.md) |
| P5-T06 | Alert Ingestion and Incident Lifecycle | `66141df` | [P5-T06](P5-T06-alert-ingestion.md) |
| P5-T07 | Integration APIs for the AI Backend | `66141df` | [P5-T07](P5-T07-ai-integration-api.md) |
| P5-T08 | Audit Logs and Notification Services | `66141df` | [P5-T08](P5-T08-audit-notifications.md) |
| P5-T09 | Redis Integration and Background Processing | `66141df` | [P5-T09](P5-T09-background-processing.md) |
| P5-T10 | Testing, API Documentation and Docker Integration | `66141df` | [P5-T10](P5-T10-testing-docs-docker.md) |

Phase 5 implemented. To start AMS, see P5-T10.

## Phase 6 - AMS React frontend

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P6-T01 | AMS React Application Foundation | `44b17a9` | [P6-T01](P6-T01-ams-react-foundation.md) |
| P6-T02 | Login and Authentication | `44b17a9` | [P6-T02](P6-T02-ams-login.md) |
| P6-T03 | AMS Dashboard | `44b17a9` | [P6-T03](P6-T03-ams-dashboard.md) |
| P6-T04 | Incident Listing and Details | `44b17a9` | [P6-T04](P6-T04-incident-pages.md) |
| P6-T05 | Incident Investigation View | `44b17a9` | [P6-T05](P6-T05-incident-investigation.md) |
| P6-T06 | Service Health Dashboard | `44b17a9` | [P6-T06](P6-T06-service-health.md) |
| P6-T07 | AI Diagnosis and Recommendation View | `44b17a9` | [P6-T07](P6-T07-ai-diagnosis.md) |
| P6-T08 | Human Approval Interface | `44b17a9` | [P6-T08](P6-T08-human-approval.md) |
| P6-T09 | Audit History and Notifications | `44b17a9` | [P6-T09](P6-T09-audit-notifications-ui.md) |
| P6-T10 | Frontend Integration and Testing | `44b17a9` | [P6-T10](P6-T10-ams-frontend-testing.md) |

Phase 6 implemented. To start the pages, see P6-T10.

## Phase 7 - Python AI backend foundation

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P7-T01 | AI Backend Project Structure | `9453435` | [P7-T01](P7-T01-ai-project-structure.md) |
| P7-T02 | FastAPI AI Service Foundation | `9453435` | [P7-T02](P7-T02-ai-service-foundation.md) |
| P7-T03 | OpenAI API Integration | `9453435` | [P7-T03](P7-T03-openai-integration.md) |
| P7-T04 | LLM Configuration and Model Management | `9453435` | [P7-T04](P7-T04-llm-configuration.md) |
| P7-T05 | Prompt Management | `9453435` | [P7-T05](P7-T05-prompt-management.md) |
| P7-T06 | Structured LLM Responses | `9453435` | [P7-T06](P7-T06-structured-responses.md) |
| P7-T07 | AI Service Integration with AMS | `9453435` | [P7-T07](P7-T07-ams-integration.md) |
| P7-T08 | AI Backend Testing and Error Handling | `9453435` | [P7-T08](P7-T08-ai-testing-errors.md) |

Phase 7 implemented. To start the AI backend, see its [README](../../ai/ams-agents/README.md).

## Phase 8 - LangChain and LangGraph Agentic AI

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P8-T01 | LangChain Integration | `03c1ed2` | [P8-T01](P8-T01-langchain-integration.md) |
| P8-T02 | LangGraph Foundation | `03c1ed2` | [P8-T02](P8-T02-langgraph-foundation.md) |
| P8-T03 | Incident Investigation Workflow | `03c1ed2` | [P8-T03](P8-T03-investigation-workflow.md) |
| P8-T04 | Evidence Collection Agent | `03c1ed2` | [P8-T04](P8-T04-evidence-agent.md) |
| P8-T05 | Incident Diagnosis Agent | `03c1ed2` | [P8-T05](P8-T05-diagnosis-agent.md) |
| P8-T06 | Resolution Planning Agent | `03c1ed2` | [P8-T06](P8-T06-planning-agent.md) |
| P8-T07 | Multi-Agent Orchestration | `03c1ed2` | [P8-T07](P8-T07-orchestration.md) |
| P8-T08 | Agent State and Memory Management | `03c1ed2` | [P8-T08](P8-T08-state-and-memory.md) |
| P8-T09 | Agent Evaluation Framework | `03c1ed2` | [P8-T09](P8-T09-agent-evaluation.md) |
| P8-T10 | Agent Workflow Testing | `03c1ed2` | [P8-T10](P8-T10-agent-testing.md) |

Phase 8 implemented. The reasons are in [ADR-008](../adr/ADR-008-langgraph-workflow.md).

## Phase 9 - RAG and Knowledge Base

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P9-T01 | Knowledge Base Foundation | `ebad9bd` | [P9-T01](P9-T01-knowledge-base.md) |
| P9-T02 | Document Ingestion | `ebad9bd` | [P9-T02](P9-T02-document-ingestion.md) |
| P9-T03 | Document Chunking and Metadata | `ebad9bd` | [P9-T03](P9-T03-chunking-metadata.md) |
| P9-T04 | Embedding Generation | `ebad9bd` | [P9-T04](P9-T04-embeddings.md) |
| P9-T05 | pgvector Integration | `ebad9bd` | [P9-T05](P9-T05-pgvector.md) |
| P9-T06 | Semantic Search and Retrieval | `ebad9bd` | [P9-T06](P9-T06-semantic-search.md) |
| P9-T07 | RAG Pipeline | `ebad9bd` | [P9-T07](P9-T07-rag-pipeline.md) |
| P9-T08 | Context-Aware Incident Diagnosis | `ebad9bd` | [P9-T08](P9-T08-context-aware-diagnosis.md) |
| P9-T09 | RAG Evaluation | `ebad9bd` | [P9-T09](P9-T09-rag-evaluation.md) |

Phase 9 implemented. The reasons are in [ADR-009](../adr/ADR-009-rag-pgvector.md).

## Phase 10 - MCP Integration

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P10-T01 | MCP Architecture and Foundation | `be3696b` | [P10-T01](P10-T01-mcp-architecture.md) |
| P10-T02 | Python MCP Client | `be3696b` | [P10-T02](P10-T02-mcp-client.md) |
| P10-T03 | MCP Server Foundation | `be3696b` | [P10-T03](P10-T03-mcp-server.md) |
| P10-T04 | ShopSphere MCP Tools | `be3696b` | [P10-T04](P10-T04-shopsphere-tools.md) |
| P10-T05 | Database Diagnostic Tools | `be3696b` | [P10-T05](P10-T05-database-tools.md) |
| P10-T06 | Log Analysis Tools | `be3696b` | [P10-T06](P10-T06-log-tools.md) |
| P10-T07 | Service Health and Monitoring Tools | `be3696b` | [P10-T07](P10-T07-monitoring-tools.md) |
| P10-T08 | MCP Tool Execution and Error Handling | `be3696b` | [P10-T08](P10-T08-tool-errors.md) |
| P10-T09 | MCP Integration Testing | `be3696b` | [P10-T09](P10-T09-mcp-testing.md) |

Phase 10 implemented. The reasons are in [ADR-010](../adr/ADR-010-mcp.md).

## Phase 11 - External Integrations

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P11-T01 | ServiceNow Integration Foundation | `a41220f` | [P11-T01](P11-T01-servicenow-foundation.md) |
| P11-T02 | Incident Synchronization | `a41220f` | [P11-T02](P11-T02-incident-synchronization.md) |
| P11-T03 | External Monitoring Integration | `a41220f` | [P11-T03](P11-T03-external-monitoring.md) |
| P11-T04 | Notification Integration | `a41220f` | [P11-T04](P11-T04-notifications.md) |
| P11-T05 | Webhook Integration | `a41220f` | [P11-T05](P11-T05-webhooks.md) |
| P11-T06 | External API Authentication | `a41220f` | [P11-T06](P11-T06-api-authentication.md) |
| P11-T07 | Integration Failure Handling and Retries | `a41220f` | [P11-T07](P11-T07-failure-handling.md) |
| P11-T08 | Integration Testing | `a41220f` | [P11-T08](P11-T08-integration-testing.md) |

Phase 11 implemented, tested with simulated systems. The reasons are in [ADR-011](../adr/ADR-011-external-integrations.md).

## Phase 12 - Guardrails and Human Approval

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P12-T01 | Guardrails Architecture | `25cb8b4` | [P12-T01](P12-T01-guardrails-architecture.md) |
| P12-T02 | Input Validation and Sanitization | `25cb8b4` | [P12-T02](P12-T02-input-validation.md) |
| P12-T03 | Prompt Injection Protection | `25cb8b4` | [P12-T03](P12-T03-prompt-injection.md) |
| P12-T04 | LLM Output Validation | `25cb8b4` | [P12-T04](P12-T04-output-validation.md) |
| P12-T05 | Tool Allowlist and Access Control | `25cb8b4` | [P12-T05](P12-T05-tool-access.md) |
| P12-T06 | Risk Scoring Engine | `25cb8b4` | [P12-T06](P12-T06-risk-scoring.md) |
| P12-T07 | Human Approval Workflow | `25cb8b4` | [P12-T07](P12-T07-human-approval.md) |
| P12-T08 | Sensitive Data Redaction | `25cb8b4` | [P12-T08](P12-T08-redaction.md) |
| P12-T09 | Audit and Policy Enforcement | `25cb8b4` | [P12-T09](P12-T09-audit-policy.md) |
| P12-T10 | Guardrail Security Evaluations | `25cb8b4` | [P12-T10](P12-T10-security-evaluation.md) |

Phase 12 implemented. The attacks on the real model have not run yet. The reasons are in [ADR-012](../adr/ADR-012-guardrails.md).

## Phase 13 - Root Cause Analysis and Automated Remediation

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P13-T01 | Root Cause Analysis Engine | `1bc2139` | [P13-T01](P13-T01-root-cause-analysis.md) |
| P13-T02 | Failure Pattern Identification | `1bc2139` | [P13-T02](P13-T02-failure-patterns.md) |
| P13-T03 | Remediation Recommendation Engine | `1bc2139` | [P13-T03](P13-T03-recommendations.md) |
| P13-T04 | Remediation Workflow Orchestration | `1bc2139` | [P13-T04](P13-T04-workflow.md) |
| P13-T05 | Automated Remediation Tools | `1bc2139` | [P13-T05](P13-T05-remediation-tools.md) |
| P13-T06 | Approval-Based Remediation Execution | `1bc2139` | [P13-T06](P13-T06-approval-execution.md) |
| P13-T07 | Post-Remediation Verification | `1bc2139` | [P13-T07](P13-T07-verification.md) |
| P13-T08 | Rollback and Recovery | `1bc2139` | [P13-T08](P13-T08-rollback.md) |
| P13-T09 | Remediation Audit and Reporting | `1bc2139` | [P13-T09](P13-T09-audit-reporting.md) |
| P13-T10 | End-to-End Remediation Testing | `1bc2139` | [P13-T10](P13-T10-end-to-end-testing.md) |

Phase 13 implemented, and switched off by default. The reasons are in [ADR-013](../adr/ADR-013-remediation.md).

## Phase 14 - AWS Deployment and Terraform

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P14-T01 | AWS Architecture Setup | `d43cf03` | [P14-T01](P14-T01-aws-architecture.md) |
| P14-T02 | VPC and Networking | `d43cf03` | [P14-T02](P14-T02-networking.md) |
| P14-T03 | ECR Container Registry | `d43cf03` | [P14-T03](P14-T03-container-registry.md) |
| P14-T04 | ECS Deployment | `d43cf03` | [P14-T04](P14-T04-ecs.md) |
| P14-T05 | RDS PostgreSQL | `d43cf03` | [P14-T05](P14-T05-rds.md) |
| P14-T06 | Redis Deployment | `d43cf03` | [P14-T06](P14-T06-redis.md) |
| P14-T07 | Secrets Manager and IAM | `d43cf03` | [P14-T07](P14-T07-secrets-iam.md) |
| P14-T08 | Terraform Infrastructure Automation | `d43cf03` | [P14-T08](P14-T08-terraform.md) |
| P14-T09 | CI/CD Deployment Pipeline | `d43cf03` | [P14-T09](P14-T09-deployment-pipeline.md) |
| P14-T10 | AWS Monitoring and Alerts | `d43cf03` | [P14-T10](P14-T10-monitoring.md) |

Phase 14 exists as code and documents. Nothing was created on AWS. The reasons are in [ADR-014](../adr/ADR-014-aws.md).

## Phase 15 - Production Hardening and Security

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P15-T01 | Application Security Review | `b209367` | [P15-T01](P15-T01-security-review.md) |
| P15-T02 | API Security Testing | `b209367` | [P15-T02](P15-T02-api-security-testing.md) |
| P15-T03 | Load and Performance Testing | `b209367` | [P15-T03](P15-T03-load-testing.md) |
| P15-T04 | Resilience and Failure Testing | `b209367` | [P15-T04](P15-T04-resilience-testing.md) |
| P15-T05 | Database Performance Optimization | `b209367` | [P15-T05](P15-T05-database-performance.md) |
| P15-T06 | AI Response Quality Evaluation | `b209367` | [P15-T06](P15-T06-ai-response-quality.md) |
| P15-T07 | End-to-End AI Workflow Evaluation | `b209367` | [P15-T07](P15-T07-ai-workflow-evaluation.md) |
| P15-T08 | Automated Evaluation CI Pipeline | `b209367` | [P15-T08](P15-T08-evaluation-pipeline.md) |
| P15-T09 | Cost and Token Usage Monitoring | `b209367` | [P15-T09](P15-T09-cost-monitoring.md) |
| P15-T10 | Production Readiness Review | `b209367` | [P15-T10](P15-T10-production-readiness.md) |

Phase 15 implemented. What is still missing for real customers is in the [readiness review](P15-T10-production-readiness.md).

## Phase 16 - Final Demo, Testing and Documentation

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P16-T01 | Complete System Integration Testing | `9a08bc4` | [P16-T01](P16-T01-integration-testing.md) |
| P16-T02 | End-to-End Incident Simulation | `9a08bc4` | [P16-T02](P16-T02-incident-simulation.md) |
| P16-T03 | AI Diagnosis Demonstration | `9a08bc4` | [P16-T03](P16-T03-diagnosis-demonstration.md) |
| P16-T04 | Human-Approved Remediation Demonstration | `9a08bc4` | [P16-T04](P16-T04-approval-demonstration.md) |
| P16-T05 | Automated Remediation Demonstration | `9a08bc4` | [P16-T05](P16-T05-remediation-demonstration.md) |
| P16-T06 | Architecture Documentation | `9a08bc4` | [P16-T06](P16-T06-architecture-documentation.md) |
| P16-T07 | API and Deployment Documentation | `9a08bc4` | [P16-T07](P16-T07-api-deployment-documentation.md) |
| P16-T08 | Project Demo and Presentation | `9a08bc4` | [P16-T08](P16-T08-demo-presentation.md) |
| P16-T09 | Resume and Portfolio Documentation | `9a08bc4` | [P16-T09](P16-T09-portfolio.md) |

Phase 16 implemented.

## Phase 17 - AI Evaluation and Continuous Quality Engineering

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P17-T01 | Evaluation Framework and Architecture | `5216197` | [P17-T01](P17-T01-evaluation-architecture.md) |
| P17-T02 | Golden Dataset and Test Case Management | `5216197` | [P17-T02](P17-T02-golden-dataset.md) |
| P17-T03 | LLM Response Quality Evaluation | `5216197` | [P17-T03](P17-T03-response-quality.md) |
| P17-T04 | RAG Retrieval Evaluation | `5216197` | [P17-T04](P17-T04-rag-retrieval.md) |
| P17-T05 | RAG Answer Faithfulness and Relevance | `5216197` | [P17-T05](P17-T05-faithfulness-relevance.md) |
| P17-T06 | Agent Workflow Evaluation | `5216197` | [P17-T06](P17-T06-agent-workflow.md) |
| P17-T07 | MCP Tool Selection and Execution | `5216197` | [P17-T07](P17-T07-tool-evaluation.md) |
| P17-T08 | Root Cause Analysis Accuracy | `5216197` | [P17-T08](P17-T08-root-cause-accuracy.md) |
| P17-T09 | Remediation Recommendation Evaluation | `5216197` | [P17-T09](P17-T09-remediation-evaluation.md) |
| P17-T10 | Guardrail and Prompt Injection Evaluation | `5216197` | [P17-T10](P17-T10-guardrail-evaluation.md) |
| P17-T11 | Human Approval and Risk Classification | `5216197` | [P17-T11](P17-T11-risk-classification.md) |
| P17-T12 | End-to-End Incident Resolution | `5216197` | [P17-T12](P17-T12-end-to-end-resolution.md) |
| P17-T13 | Regression Evaluation Suite | `5216197` | [P17-T13](P17-T13-regression-suite.md) |
| P17-T14 | LLM Cost, Latency and Token Usage | `5216197` | [P17-T14](P17-T14-cost-latency.md) |
| P17-T15 | Automated Evaluation Pipeline in CI/CD | `5216197` | [P17-T15](P17-T15-evaluation-pipeline.md) |
| P17-T16 | Evaluation Reports and Quality Dashboards | `5216197` | [P17-T16](P17-T16-reports-dashboard.md) |

Phase 17 implemented. This was the last phase of the roadmap.

## Phase 18 - Microservices for the shop

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P18-T01 | Service Boundaries | `c49735e` | [P18-T01](P18-T01-service-boundaries.md) |
| P18-T02 | Shared Library (Service Chassis) | `c49735e` | [P18-T02](P18-T02-service-chassis.md) |
| P18-T03 | Service Discovery and Central Configuration | `c49735e` | [P18-T03](P18-T03-discovery-configuration.md) |
| P18-T04 | identity-service and Tokens | `c49735e` | [P18-T04](P18-T04-identity-service.md) |
| P18-T05 | catalog-service with a Read Model | `c49735e` | [P18-T05](P18-T05-catalog-service.md) |
| P18-T06 | inventory-service with Reservations | `c49735e` | [P18-T06](P18-T06-inventory-service.md) |
| P18-T07 | cart-service | `c49735e` | [P18-T07](P18-T07-cart-service.md) |
| P18-T08 | payment-service | `c49735e` | [P18-T08](P18-T08-payment-service.md) |
| P18-T09 | order-service and the Checkout Saga | `c49735e` | [P18-T09](P18-T09-order-service.md) |
| P18-T10 | Gateway | `c49735e` | [P18-T10](P18-T10-gateway.md) |
| P18-T11 | Monitoring and Repair of Many Services | `c49735e` | [P18-T11](P18-T11-operations.md) |
| P18-T12 | System, Failure and Load Tests | `c49735e` | [P18-T12](P18-T12-system-tests.md) |

Phase 18 implemented.

## Phase 19 - Closing the security gaps

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P19-T01 | Keycloak as Identity Provider | `80e3a41` | [P19-T01](P19-T01-keycloak.md) |
| P19-T02 | customer-service, and One Check for All Tokens | `80e3a41` | [P19-T02](P19-T02-customer-service.md) |
| P19-T03 | Login in the Web Shop (OpenID Connect, PKCE, Refresh Tokens) | `80e3a41` | [P19-T03](P19-T03-web-login.md) |
| P19-T04 | A RabbitMQ Login for Each Service | `80e3a41` | [P19-T04](P19-T04-rabbitmq-logins.md) |
| P19-T05 | Monitoring, CI and AWS with Keycloak | `80e3a41` | [P19-T05](P19-T05-operations.md) |
| P19-T06 | Tests and Their Results | `80e3a41` | [P19-T06](P19-T06-tests.md) |

Phase 19 implemented.

## Phase 20 - AI upgrades

| Ticket | Title | Commit | Document |
|---|---|---|---|
| P20-T01 | Incidents of the New Services | `PENDING` | [P20-T01](P20-T01-evaluation-data.md) |
| P20-T02 | Parallel Specialists and a Lead | `PENDING` | [P20-T02](P20-T02-parallel-specialists.md) |
| P20-T03 | Traces of an Investigation | `PENDING` | [P20-T03](P20-T03-ai-tracing.md) |
| P20-T04 | Reranking in the Knowledge Base | `PENDING` | [P20-T04](P20-T04-reranking.md) |
| P20-T05 | A Second Model Stands In | `PENDING` | [P20-T05](P20-T05-model-fallback.md) |
| P20-T06 | Measured Before and After | `PENDING` | [P20-T06](P20-T06-results.md) |

Phase 20 implemented.

**Reading older tickets:** they describe the rules of the shop, which are still the same. The code moved from `backend/shopsphere-api` to the services. Where a
ticket of phases 1 to 17 names a package, look here:

| Package in the ticket | Now |
|---|---|
| `customer` | `customer-service` (in Phase 18: `identity-service`) |
| `auth`, `security` (login and tokens) | Keycloak. Each service checks tokens with `shopsphere-common/security` |
| `product`, `category`, `cache` | `catalog-service` |
| `inventory` | `inventory-service` |
| `cart` | `cart-service` |
| `order`, `checkout` | `order-service` |
| `payment` | `payment-service` |
| `messaging`, `exception`, `observability`, `fault` | `shopsphere-common` |

The alert `ApiDown` is now `ServiceDown`. `JWT_SECRET` and `JWT_PRIVATE_KEY` no longer exist.

## Rework of Phases 1 to 6

After Phase 7, the earlier phases were raised to production standard. The ticket documents describe the current
code; the reasons are in [Design patterns](../architecture/design-patterns.md) and in
[ADR-005](../adr/ADR-005-checkout-saga.md), [ADR-006](../adr/ADR-006-transactional-outbox.md) and
[ADR-007](../adr/ADR-007-ports-and-adapters-ai.md). Commit: `9ff1d61`.
