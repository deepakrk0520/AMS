# P19-T05 - Monitoring, CI and AWS with Keycloak

## Monitoring

| What | Where |
|---|---|
| Keycloak is down | The alert `ServiceDown`, as for the services of the shop. AMS can restart it after an approval |
| Logins and sign-ups per minute | Grafana, dashboard *Business*. The numbers come from Keycloak |
| Who signed in, and failed logins | The administration of Keycloak, kept for 30 days |
| A service has the wrong password for RabbitMQ | The runbook *EventsNotDelivered* says what to do |

The runbooks say what customers notice when `keycloak` or `customer-service` is away. The agents read them.

## CI

`Jenkinsfile` builds `customer-service`. `Jenkinsfile.deploy` also builds the image of Keycloak, and prepares the logins of RabbitMQ after the databases.

## AWS (design only, never deployed)

| Part | Solution |
|---|---|
| Keycloak | A container of its own, two in production. They find each other through the database |
| The way in | The load balancer passes on `/realms/shopsphere` and `/resources`. Its administration cannot be reached from the internet |
| RabbitMQ | `broker-setup` runs the same script as on a laptop |
| Secrets | Each program can read only its own. A test checks that no service can read the admin password of RabbitMQ, and that only `order-service` and Keycloak know the secret of `order-service` |

That two instances find each other was tried on a laptop: both logged a common view with two members.

**Price:** one more container, and a second in production. Estimate it before you deploy, with the calculator of AWS. The table in [P14-T01](P14-T01-aws-architecture.md) was made before.

## Verify

```bash
docker build -t shopsphere-terraform infrastructure/terraform
```

[infrastructure/terraform/README.md](../../infrastructure/terraform/README.md) has the commands for the tests. They need no AWS account.

## Known limits

- On AWS, the administration of Keycloak can only be reached from inside the network. A person needs a tunnel (ECS Exec or Session Manager), which is not part of the design.
