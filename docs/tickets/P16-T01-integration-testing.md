# P16-T01 - Complete System Integration Testing

## Goal

Know that all parts work **together**, and which test proves what.

## The levels

| Level | Tests | Real | Time |
|---|---|---|---|
| Services of the shop | 256 | Each service alone, with PostgreSQL, Redis, RabbitMQ. The others are simulated | 1 minute |
| AMS | 259 | API, PostgreSQL, Redis | 1 minute |
| Agents and MCP server | 144 | The graph, PostgreSQL with pgvector. The model is simulated | seconds |
| Pages of the shop and of AMS | 29 and 39 | The pages. The API is simulated | seconds |
| Terraform | 7 | Nothing on AWS | seconds |
| **Whole system** | 14 | All containers. Simulated: OpenAI, ServiceNow, chat | 16 minutes |
| Resilience | 13 | The shop and AMS, some parts killed | 9 minutes |
| Load | 1 script | The shop | 2 minutes |
| Evaluation of the AI | [P15-T06](P15-T06-ai-response-quality.md) | Free part without a model | seconds |

Many small tests, few large ones: this is the **test pyramid**. A small test says exactly what is broken. A large one says that something between the parts is broken, which no small test can see.

## What the test of the whole system covers

| Way through the system | Checked |
|---|---|
| Browser, nginx, API, database | Pages, purchase, security headers, limit for logins |
| Purchase, metrics, logs, trace | The same purchase can be found in all three |
| Cancelled order, RabbitMQ, refund | The refund arrives |
| Failure, Prometheus, Alertmanager, AMS | Alerts fire, one incident per service, incidents end by themselves |
| Incident, agents, MCP, Prometheus, Loki, database | The analysis contains real values and the right runbooks |
| Dangerous proposal of the model | Blocked |
| Personal data | No email address reaches the model |
| Incident, ServiceNow, chat, webhook | Created there, and closed there, too |
| Frozen API, approval, executor, check | Restarted after the approval, and not before |
| Limits of the executor and of the MCP database user | Everything else is refused |
| Grafana | Each query of each dashboard works |

## Run it

```bash
node --test tests/infrastructure/infrastructure.test.mjs
```

```bash
node --test tests/resilience/resilience.test.mjs
```

One after the other, because both use the Compose project `shopsphere-test`. Each one builds everything, starts its own containers with new passwords, and removes them.

## Results

The current results, with the microservices: [P18-T12](P18-T12-system-tests.md). The first ones:

All tests passed on 2026-12-31, on a MacBook with 24 GB. The two large ones: 14 of 14 in 12 minutes, 7 of 7 in 6 minutes.

The first run of the large test failed: 12 of 14. Nothing was wrong with the system.

- A new check expected the runbook of the payment provider. The incident had three alerts at the same time, and the search named the runbook of another one. That is right, too, so the check now accepts each of the three.
- The other failure only followed from the first one. The failed test had stopped before it switched off its failures.

## Changed in this ticket

- The test of the whole system checks the **names** of the runbooks and real numbers in the evidence.
- The resilience test makes a backup of the shop and restores it.
- Two tests compare the [API documents](P16-T07-api-deployment-documentation.md) with the applications.

## Known limits

- Not in Jenkins: the test needs about 8 GB of memory and the ports of a whole system. It is run by hand before a phase ends.
- No test clicks through the pages in a real browser. For this ticket it was done once, with a script that is not part of the repository. The next step would be Playwright.
- Nothing runs against the real OpenAI, ServiceNow, Slack or AWS.
