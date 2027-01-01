# P14-T04 - ECS Deployment

## Words

| ECS | In Compose |
|---|---|
| Task definition | The description of a service in `docker-compose.yml` |
| Task | A running container |
| Service | `restart: unless-stopped`, and more: it replaces broken tasks and updates them |
| Fargate | AWS provides the computer. We never see it |

## One module, 17 programs

`modules/service` contains everything that a program needs: its log group, its two roles, its description and its service. `services.tf` is only a table with the differences.

## Updates without a break

1. ECS starts the new container next to the old one.
2. When it is healthy, the load balancer sends visitors there, and the old one ends.
3. If it does not get healthy, ECS goes back by itself (*deployment circuit breaker*).

The worker is an exception: it contains the clock, and two clocks would start each task twice. So the old one stops first.

## Names

Services find each other with DNS, for example `ams-api.shopsphere.internal`. The alternative, *Service Connect*, adds a proxy to each container and offers more metrics, but Prometheus would no longer see each container.

The services of the shop use Eureka, as on a laptop ([P18-T03](P18-T03-discovery-configuration.md)). DNS only leads them to `discovery-service`, `config-service` and the public keys.

## The load balancer

| Address | Goes to | For |
|---|---|---|
| `shop.<domain>/api/*` | gateway | everybody |
| `shop.<domain>/*` | web | everybody |
| `ams.<domain>/api/v1/monitoring/events` | ams-api | everybody with the key |
| `ams.<domain>/*` | ams-api, ams-web | allowed addresses only |
| anything else | | 403 |

So `/actuator` and `/metrics` cannot be reached from outside. nginx no longer passes on `/api`; the load balancer does it.

## Known limits

- No automatic scaling yet. It needs load tests first (Phase 15).
- Automated remediation is off here: the executor needs a Docker socket. A version for ECS would ask ECS for a new deployment ([P13-T05](P13-T05-remediation-tools.md)).
