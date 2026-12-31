# ADR-014: ECS Fargate and Managed Data Services

## Status

Accepted as code. Not deployed yet.

## Context

The system has nine programs, three databases, a cache and a message broker. One person runs it. It should cost little, and the way to a real production system should be visible.

## Decision

- Containers on ECS Fargate, data in RDS, ElastiCache and Amazon MQ, everything described with Terraform.
- One variable, `production`, switches from cheap to fault-tolerant.
- Deployments only by hand, with a plan that a person confirms.

## Reasons

- Fargate has no servers to update, and no cluster to pay for while nothing runs.
- Managed databases take over backups and updates, which are the most dangerous part to do yourself.
- A push that deploys by itself needs good tests on a real environment first. We do not have one.

## Alternatives

- **EKS:** the standard for many teams and services. Too much for this size.
- **One EC2 server with Docker Compose:** about 30 USD per month and simple, but no fault tolerance and little to learn.
- **Lambda:** the shop needs a constantly running JVM, and AMS a clock.

## Consequences

- About 175 USD per month if it runs all the time.
- The NAT gateway costs almost as much as all containers together.
- Automated remediation does not work on AWS yet.

More: [Architecture and costs](../tickets/P14-T01-aws-architecture.md)
