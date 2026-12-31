# P14-T08 - Terraform Infrastructure Automation

## Structure

```
infrastructure/terraform/
  bootstrap/          once, by a person: state, registry, rights of the pipeline
  app/                everything else, by the pipeline
    network.tf  load_balancer.tf  services.tf  database.tf  redis.tf  messaging.tf  secrets.tf  monitoring.tf
    modules/service/  one program on ECS
    tests/            checks without AWS
```

Two parts, because of a chicken-and-egg problem: the pipeline needs a place for its state and rights before it can create anything.

## The state

Terraform remembers in a file what it has created. It is in S3, with old versions and with a lock, so two people cannot change AWS at the same time. Since Terraform 1.11, S3 can lock by itself, without DynamoDB.

## Tests without an account

`terraform test` with `mock_provider` plays AWS. The tests check decisions, not syntax:

- Without `running = true`, no container starts.
- The agents are off by default.
- Production has two of everything, but only one worker.
- Data is encrypted and not public.
- AMS cannot be opened to the whole internet, and `latest` is not accepted as a version.

```bash
docker build infrastructure/terraform     # format, validation and tests. Needs no AWS account
```

Jenkins does the same with each build.

## Security scan

`trivy config` was run once. These findings are left on purpose:

| Finding | Reason |
|---|---|
| The load balancer is public | It is a shop |
| Containers may connect to any address | See [P14-T02](P14-T02-networking.md) |
| No own encryption key for the bucket and the mails | The key of AWS is enough here; the mails contain only the names of alarms |
| No deletion protection, no flow logs, no audit log of RabbitMQ | Demo. `production = true` adds the first one |
| No IAM login for the database | Passwords are in Secrets Manager |
| The Terraform image runs as root | It exists only for a few minutes in the pipeline |

## Alternatives

| Alternative | Why not |
|---|---|
| CloudFormation, CDK | Only for AWS |
| OpenTofu | A good open alternative, but the code uses the newest Terraform |
| Ready-made modules for VPC and ECS | Less code, but this project is for learning, and they hide what matters |

## Known limits

- A simulated AWS accepts values that the real one refuses. **Only a real `terraform plan` and `apply` prove that it works.**
- One environment. A second one, for example for tests, needs another state key and another domain.
