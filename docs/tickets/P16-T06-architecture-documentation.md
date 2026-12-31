# P16-T06 - Architecture Documentation

## Delivered

| Document | Change |
|---|---|
| [System architecture](../architecture/system-architecture.md) | Written again |
| [AI AMS architecture](../architecture/ai-ams-architecture.md) | Written again |
| `system-overview.md` | Deleted. It was a plan, and it said the same as the first one |
| [README](../../README.md) | Written again |

The old documents described the plans of Phase 1. A document that says "planned" about something that has existed for ten phases is worse than none, because nobody knows which sentence is still true.

## What came out differently than planned

| Plan | Reality | Reason |
|---|---|---|
| Events from the shop to AMS over RabbitMQ | Alerts, logs and metrics | They already say everything, and the shop stays unaware of AMS |
| An orchestrator and four agents. One of them detects incidents, and one repairs | Three agents that only read and propose | Prometheus detects reliably and for free. A small program without AI repairs |
| Small repairs run without a person | Each one needs an approval | Nobody has measured how reliable the AI is |
| n8n for workflows | Celery, and a table for deliveries | [ADR-011](../adr/ADR-011-external-integrations.md) |
| Kubernetes | ECS Fargate, as code only | [ADR-014](../adr/ADR-014-aws.md) |
| ELK for logs | Loki | Much smaller |

## Decisions

- **Mermaid and not pictures.** GitHub draws the diagrams from text, so a change is visible in a review.
- **Two levels of the [C4 model](https://c4model.com):** context and containers. The levels below change with each commit, and the code shows them better.
- **ADRs are not changed** when a plan changes. They say what was decided and why, at that time. The architecture page names the difference.
