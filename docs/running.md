# Running It

## What you need

| Program | For |
|---|---|
| Docker Desktop, with 8 GB of memory for its containers | everything |
| Node.js 24 | the demo and the tests of the whole system |
| Java 21, [uv](https://docs.astral.sh/uv/) | only to change the code |

## Only look at it: the demo

```bash
node scripts/demo.mjs
```

It needs no settings, has its own containers and data, and removes them at the end. More: [P16-T02](tickets/P16-T02-incident-simulation.md)

## First start of your own system

**1. Settings.** Create `.env` and fill in the missing secrets. The second command may be repeated: it changes nothing that already has a value.

```bash
cp .env.example .env
```

```bash
for name in ORDER_SERVICE_SECRET ACTUATOR_PASSWORD SIMULATOR_PASSWORD AMS_JWT_SECRET AMS_ALERT_WEBHOOK_TOKEN AMS_AI_API_KEY AMS_MCP_API_KEY AMS_EXECUTOR_KEY; do
  grep -q "^$name=." .env || echo "$name=$(openssl rand -hex 32)" >> .env
done
```

The shop signs its tokens with a key of its own:

```bash
grep -q "^JWT_PRIVATE_KEY=." .env || echo "JWT_PRIVATE_KEY=$(openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -outform DER | openssl base64 -A)" >> .env
```

Then replace each `change-me` by a password of your own, **before** the first start. PostgreSQL keeps the first password it gets.

**2. Start.** Choose what you need:

| Command | Starts | Costs money? |
|---|---|---|
| `docker compose up -d` | Databases, RabbitMQ, monitoring | no |
| `docker compose --profile app up -d --build` | + the nine services of the shop, and its pages | no |
| `docker compose --profile app --profile ams up -d --build` | + AMS | no |
| `docker compose --profile app --profile ams --profile ai up -d --build` | + the agents | **with OpenAI yes**, with a [model on your computer](#a-free-model) no |
| the same with `--profile remediation` | + repairs. Needs `AMS_REMEDIATION_ENABLED=true` | as above |
| `docker compose --profile ci up -d --build` | Jenkins | no |

`AI_DAILY_BUDGET_USD` limits what the agents may spend at OpenAI per day.

### A free model

The agents can also work with a model on your own computer. It costs nothing, and no text leaves the computer. It needs Docker Desktop with Model Runner, 7 GB on the disk, and about 8 GB of free memory.

```bash
docker model pull ai/qwen3.5:9b
```

```bash
docker model pull ai/embeddinggemma
```

```bash
docker model configure --context-size 32768 ai/qwen3.5:9b
```

Then write this into `.env`:

```
OPENAI_API_KEY=not-needed
AI_MODEL=ai/qwen3.5:9b
AI_EMBEDDING_MODEL=ai/embeddinggemma
AI_REASONING_EFFORT=low
```

Try it first in the demo: `node scripts/demo.mjs --local-model`. One investigation takes one to six minutes on a Mac with M5. How good the answers are: [P17-T08](tickets/P17-T08-root-cause-accuracy.md). `docker model rm ai/qwen3.5:9b ai/embeddinggemma` removes both models again.

After a change of `AI_EMBEDDING_MODEL`, the agents make the vectors of the knowledge base again by themselves.

**3. The first users.** AMS asks for a password:

```bash
docker compose exec ams-api python -m ams.create_admin you@example.com "Your Name"
```

In the shop, register on the page, then make this user an admin and sign in again:

```bash
docker compose exec postgres psql -U shopsphere -d shopsphere -c "UPDATE identity.users SET role = 'ADMIN' WHERE email = 'you@example.com'"
```

## Addresses

| Address | What |
|---|---|
| http://localhost:8088 | Shop |
| http://localhost:8080 | Gateway: the API of the shop |
| http://localhost:8089 | AMS |
| http://localhost:3000 | Grafana |
| http://localhost:9090 | Prometheus |
| http://localhost:8000/docs | API of AMS, to try out |
| http://localhost:15672 | RabbitMQ |
| http://localhost:8081 | Jenkins |

All are open to this computer only. Each port can be changed in `.env`.

## Every day

| I want to | Command |
|---|---|
| see what runs | `docker compose ps` |
| read a log | `docker compose logs -f order-service` |
| take over a change of the code | the start command again, with `--build` |
| stop, and keep the data | `docker compose --profile "*" down` |
| run a service twice | `docker compose --profile app up -d --scale catalog-service=2` |
| break something | [Failure simulation](tickets/P4-T07-failure-simulation.md) |

`docker compose down -v` also **deletes all data**.

## Change a service

To try a change without a new image, run the service directly on your computer. It needs the databases (`docker compose up -d`), its schema, and two other services. Each command gets its own terminal, in `backend`:

```bash
docker compose run --rm database-setup
```

```bash
./mvnw -q install -DskipTests
```

```bash
./mvnw -pl config-service spring-boot:run
```

```bash
./mvnw -pl discovery-service spring-boot:run
```

```bash
set -a; . ../.env; set +a; DB_PASSWORD=$CATALOG_DB_PASSWORD ./mvnw -pl catalog-service spring-boot:run
```

| Service | Port on your computer |
|---|---|
| gateway | 8080 |
| identity, catalog, inventory, cart, order, payment | 8091 to 8096, in this order |
| discovery (with a page that lists all instances) | 8761 |
| config | 8888 |

In containers, each service uses port 8080, and only the gateway can be reached from outside.

## Backup

```bash
docker compose exec -T postgres pg_dump -U shopsphere --format=custom shopsphere > shop.dump
```

Restore it into a new, empty database, look at the result, and only then use it:

```bash
docker compose exec postgres createdb -U shopsphere restored
```

```bash
docker compose exec -T postgres pg_restore -U shopsphere --exit-on-error -d restored < shop.dump
```

The databases of AMS work the same way: service and user `ams-postgres` and `ams`. The resilience test does a backup and a restore each time.

## Tests

| Part | Folder | Command |
|---|---|---|
| Shop | `backend` | `./mvnw -T3 verify`, or `./mvnw test -pl cart-service -am` for one service. Needs only Docker: the tests start their own databases |
| AMS | `ai/ams-api` | `uv run pytest` |
| Agents | `ai/ams-agents` | `uv run pytest` |
| Pages | `frontend/shopsphere-web`, `frontend/ams-web` | `npm install`, then `npm test` |
| Everything together | the root | [P16-T01](tickets/P16-T01-integration-testing.md) |

## Problems

| Problem | Reason and solution |
|---|---|
| `password authentication failed` | The password in `.env` was changed after the first start. Use the old one, or change it in PostgreSQL with `ALTER USER` |
| `port is already allocated` | Another program uses the port. Change it in `.env` |
| A container stops at once | `docker compose logs <service>`. Mostly a secret is missing: run the command of step 1 |
| An order fails with 503 | One of the five services for a checkout is away. `docker compose ps` shows which one, and the log of `order-service` names it |
| Services do not start and wait for `database-setup` | `docker compose logs database-setup`. Mostly the password of PostgreSQL in `.env` is not the first one |
| Grafana shows no numbers for the shop | `ACTUATOR_PASSWORD` is empty, or Prometheus started before it was set |
| An incident gets no diagnosis | The profile `ai` does not run, the key of OpenAI is wrong, the free model is not installed, or the daily budget is spent. See `docker compose logs ams-ai` |
| An approval repairs nothing | Repairs are switched off, or the action is not in the [catalog](tickets/P13-T05-remediation-tools.md) |
| `no space left on device` | `docker builder prune` removes old build results |

## AWS

The code is in `infrastructure/terraform`, the steps are in [P14-T09](tickets/P14-T09-deployment-pipeline.md). **Nobody has run it**, and it would cost about as much as [P14-T01](tickets/P14-T01-aws-architecture.md) says.
