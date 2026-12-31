# P15-T10 - Production Readiness Review

The question of this review: **could real customers use this tomorrow?** The honest answer is no, not yet. The list says what is missing and why.

| Area | State | Proof |
|---|---|---|
| Correct orders, payments and stock | ready | [Resilience tests](P15-T04-resilience-testing.md), tests with simultaneous requests |
| Speed | ready for 500 requests per second on 2 CPUs | [Load tests](P15-T03-load-testing.md) |
| Access rights | ready | [Tests of all endpoints](P15-T02-api-security-testing.md) |
| Metrics, logs, traces, alerts | ready | [Phase 4](P4-T08-infrastructure-testing.md) |
| Runbook for each alert | ready, but only read by their author | `ai/ams-agents/runbooks` |
| Known holes in libraries | **limited** | Spring Boot 3.5 gets no free updates any more, see [P15-T01](P15-T01-security-review.md) |
| Backups | **only as code** | RDS has them in Terraform. The resilience test restores a copy of the local database |
| Real payment provider | **missing** | Payments are simulated |
| Secrets | **only as code** | Locally in `.env`, on AWS in Secrets Manager |
| HTTPS | **only as code** | Terraform, load balancer |
| Several instances | **only as code** | The code is prepared for it, but it never ran that way |
| Quality of the AI | **not good enough to work alone** | Measured with a free model: [P17-T08](P17-T08-root-cause-accuracy.md) |
| Data protection (GDPR) | **missing** | Customers cannot delete or export their data |
| Penetration test by others | **missing** | |

## The three things I would do first

1. **Get security updates for Spring again.** This project stays on Spring Boot 3.5 on purpose, which is fine on one computer. A shop on the internet would need paid support for 3.5, or version 4.
2. **Restore a backup of AWS.** A backup that nobody has restored is only a hope.
3. **Collect real incidents** and evaluate the AI with them. The 13 cases of today are invented.

## What was found by testing instead of reading

| Found by | Bug |
|---|---|
| Security test | A strange `?sort=` gave an error 500 |
| Load test | Two simultaneous checkouts of one customer blocked each other (*deadlock*) |
| Resilience test | A database outage logged out all customers |
| Image scan | Libraries with known security holes |

None of these was found by the unit and integration tests that existed before. Each kind of test sees something else.
