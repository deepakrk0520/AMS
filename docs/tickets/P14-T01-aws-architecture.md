# P14-T01 - AWS Architecture Setup

> **Nothing is deployed.** This phase contains code and documents only. No AWS account was used, and nothing costs money until somebody runs it.

## The picture

```
                        Internet
                           |
          shop.<domain>    |    ams.<domain> (only allowed addresses)
                           v
   public subnets    Load balancer (HTTPS)          NAT gateway --> OpenAI
                      |         |      |                 ^
   private subnets    v         v      v                 |
   (ECS Fargate)     web     gateway  ams-web, ams-api   |
                                |      ams-worker        |
                     six services, discovery, config     |
                  prometheus, alertmanager,   ams-ai, ams-mcp (optional)
                                |
   data subnets       PostgreSQL (RDS)   Valkey   RabbitMQ (Amazon MQ)
```

## From the laptop to AWS

| Docker Compose | AWS | Ticket |
|---|---|---|
| The network | VPC with three kinds of subnets | [P14-T02](P14-T02-networking.md) |
| Images on the laptop | ECR | [P14-T03](P14-T03-container-registry.md) |
| Containers | ECS Fargate | [P14-T04](P14-T04-ecs.md) |
| Three PostgreSQL containers | One RDS server with three databases | [P14-T05](P14-T05-rds.md) |
| Two Redis containers | One ElastiCache with Valkey | [P14-T06](P14-T06-redis.md) |
| RabbitMQ | Amazon MQ | below |
| `.env` | Secrets Manager | [P14-T07](P14-T07-secrets-iam.md) |
| Loki, Grafana, Tempo | CloudWatch for logs; no traces | [P14-T10](P14-T10-monitoring.md) |

The same images run in both places. Only the settings differ.

## Decisions

| Question | Choice | Alternative, and why not |
|---|---|---|
| Containers | ECS Fargate | EKS (Kubernetes): the control plane alone costs money every hour, and for 17 programs it is a lot to learn and update |
| Processor | ARM (Graviton) | X86 costs about 80 % more per core in Mumbai |
| Pages of React | nginx container, as on the laptop | S3 with CloudFront is cheaper and faster, but a second way of building and deploying |
| RabbitMQ | Amazon MQ | SQS is cheaper, but the code of the shop would have to change |
| Region | Mumbai | Close to the customers, who pay in rupees |

## What it costs per month

Prices of AWS for Mumbai, read from the public price list on 2026-12-31, for 730 hours, **without tax**.

| Part | Calculation | USD |
|---|---|---|
| Nine services of the shop | 4 cores x 0.02383 + 9 GB x 0.00261 per hour | 87 |
| Other containers, without agents | 1.5 cores + 3.5 GB | 33 |
| NAT gateway | 0.056 per hour | 41 |
| Amazon MQ, mq.t3.micro | 0.0291 per hour + 20 GB | 24 |
| Load balancer | 0.0239 per hour, little traffic | 19 |
| RDS, db.t4g.micro | 0.021 per hour + 20 GB | 18 |
| Valkey, cache.t4g.micro | 0.016 per hour | 12 |
| Three public IPv4 addresses | 0.005 per hour each | 11 |
| Secrets, logs, alarms, DNS, images | estimated | 7 |
| **Total** | | **about 250** |

| Variant | USD per month |
|---|---|
| With the agents | about 265, plus OpenAI |
| All containers stopped (`running = false`) | about 130 |
| `production = true` | about 455, plus more metrics |
| Everything removed (`terraform destroy`) | almost nothing |

**Microservices cost more.** Each service needs its own memory, also when nobody uses it. The nine services are a third of this bill. That is a fair question in an
interview, and the honest answer is: for a shop of this size, the money buys independence, not speed.

Not included: the domain, data traffic, and tax. For a demo, create everything in the morning and destroy it in the evening: that is about 8 USD per day. The
[AWS Pricing Calculator](https://calculator.aws) shows current prices.

## Before the first deployment

You need an AWS account with two-factor login for the root user, a domain with a hosted zone in Route 53, and the steps in [P14-T09](P14-T09-deployment-pipeline.md).

## Known limits

- The code was checked with a simulated AWS. The first real deployment will probably show small mistakes, for example a version that AWS no longer offers.
- One region. If all of Mumbai fails, the shop is down.
