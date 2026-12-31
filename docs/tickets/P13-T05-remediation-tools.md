# P13-T05 - Automated Remediation Tools

## The executor

`ams_executor` is a small program of its own, with two changes and nothing else:

| Request | Effect |
|---|---|
| `GET /targets/{name}` | State of the container |
| `POST /targets/{name}/restart` | Restart; the program gets 30 seconds to stop |
| `POST /targets/{name}/cpus` | Another CPU limit, between 0.5 and 4 |

## Why a separate program

Whoever controls the Docker socket controls the whole computer. AMS has a login page and reads texts of strangers, so it must not have that access.

| Protection | Where |
|---|---|
| Only this container mounts the socket | `docker-compose.yml` |
| No published port. Only the worker shares its network, not even the API of AMS | network `remediation` |
| A key of its own | `AMS_EXECUTOR_KEY` |
| Its own list of targets. AMS cannot extend it. Databases are missing on purpose | `EXECUTOR_TARGETS` |
| It finds containers by their Compose project, so other containers are out of reach | `docker.py` |
| Read-only, no Linux capabilities | `docker-compose.yml` |

## The catalog in AMS

`ams/remediation/catalog.py` uses the pattern **Command**: each action can describe itself, run, and, if possible, go back. A new action is one new class, and one new route in the executor.

SCALE gives 50 % more CPU to the running container. More containers of the same service would need a load balancer, and the shop publishes a fixed port.

## Switch it on

It is off by default. In `.env`:

```bash
AMS_REMEDIATION_ENABLED=true
AMS_EXECUTOR_KEY=<openssl rand -hex 32>
API_CPUS=2        # only for SCALE
```

Then:

```bash
docker compose --profile app --profile ams --profile remediation up -d --build
```

**From then on, an approval restarts your real containers.** To stop everything at once:

```bash
docker compose stop ams-executor
```

## Known limits

- The executor trusts the worker. It does not check itself whether a person has approved. An order signed by the approval would be the next step.
- The executor itself still has full access to Docker. A socket proxy that allows only a few paths would be one more wall.
- On AWS there is no Docker socket. There, the executor would call the API of ECS. AMS itself would not change.
- A new CPU limit is lost when Compose creates the container again.
