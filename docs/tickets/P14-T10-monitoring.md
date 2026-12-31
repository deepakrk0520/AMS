# P14-T10 - AWS Monitoring and Alerts

## Who watches what

| What | Watched by | Way to AMS |
|---|---|---|
| The programs: errors, slow answers, payments | Prometheus, with the same rules as on the laptop | Alertmanager |
| What AWS runs: database, Valkey, RabbitMQ, load balancer | CloudWatch | EventBridge |
| Costs | AWS Budgets | Mail only |

## Alarms of AWS open incidents

```
CloudWatch alarm --+--> mail
                   +--> EventBridge --> POST ams.<domain>/api/v1/monitoring/events --> incident
```

EventBridge brings the message into the form that AMS already knows from other monitoring systems ([P11-T03](P11-T03-external-monitoring.md)). There is no Lambda and no new code. When the alarm ends, the incident ends.

The mail is a second way on purpose: if AMS itself is down, it cannot report that.

## Seven alarms

Database: CPU, connections, free storage. Valkey: memory. RabbitMQ: waiting messages. Shop: errors, and no healthy container. Each one needs 3 bad minutes out of 5, so a short peak wakes nobody.

## Logs for the agents

On AWS, logs go to CloudWatch and not to Loki. The agents ask through the port `Logs`, so only one new adapter was needed: `ams_mcp/adapters/cloudwatch.py`. Tools, prompts and agents are unchanged. This is what *Ports and Adapters* is for.

The rules stay the same: no logs of AMS, at most 30 lines, and a text cannot change the query.

## Costs

A mail arrives at 50 % of the monthly budget, and when AWS expects more than 100 %. **A budget only warns. It stops nothing.**

## Verify

```bash
cd ai/ams-agents && uv run pytest tests/test_cloudwatch.py     # with a simulated CloudWatch
docker build -f infrastructure/aws/prometheus/Dockerfile infrastructure
```

## Known limits

- Prometheus and Alertmanager keep their data only as long as the container lives. Amazon Managed Prometheus would be the next step.
- No Grafana and no traces on AWS. The links "Logs" and "Metrics" in the pages of AMS lead to the Grafana of the laptop.
- The numbers in the alarms are estimates.
