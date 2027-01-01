# P18-T03 - Service Discovery and Central Configuration

## Goal

Services find each other without fixed addresses, and get their settings from one place.

## Discovery

Each service reports to `discovery-service` (Eureka) every 5 seconds. After 15 seconds without a report, it is removed. Who wants to call `cart-service` has the list
and takes one instance after the other.

Try it: with a second instance, half of the requests go to each one.

```bash
docker compose --profile app up -d --scale catalog-service=2
```

## Configuration

| File in `config-service/.../service-config` | For |
|---|---|
| `application.properties` | all services |
| `<service>.properties` | one service |
| environment variables | everything that differs from place to place, and all secrets |

`config-service` sends `${DB_PASSWORD}` as it is. The service puts its own value in. So the place that everybody can ask knows no secret.

## What if they are away?

| Away | New services | Running services |
|---|---|---|
| `config-service` | wait and try again | notice nothing |
| `discovery-service` | start, but find nobody | go on with the last list |

## Decisions

- **Settings as files in the same repository**, and not in a Git repository of their own. A setting and the code that reads it change in one commit. The price: a new
  setting needs a new image of `config-service`.
- **No refresh while running.** Services read settings once. A restart is easier to understand than a service that changes its behaviour at some moment.
- **The registry runs once.** Two would copy each other. For this size, the lists in the services are protection enough.

## A bug that the system test found

`config-service` chose its file storage with `spring.profiles.active=native`. The demo sets the same name as an environment variable, which replaced it, and nothing
started. Now it is `spring.profiles.include`, which adds.

## Known limits

- Eureka and the configuration have no password. Only the gateway can be reached from outside.
