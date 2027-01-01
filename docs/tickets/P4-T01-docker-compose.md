# P4-T01 - Consolidated Docker Compose Environment

## Goal

Start everything that belongs to ShopSphere with one command.

## Delivered

- The web shop now has a container too, so the whole product runs in Docker.
- Loki, Alloy, Tempo and two metric exporters joined the monitoring part.
- A second, separate copy of the environment can run next to the first.

## Start

Add these values to `.env` once. An existing `.env` from Phase 1 does not have them:

```bash
ORDER_SERVICE_SECRET=<openssl rand -hex 32>
ACTUATOR_PASSWORD=<openssl rand -base64 24>
```

| Command | Starts |
|---|---|
| `docker compose up -d` | PostgreSQL, Redis, RabbitMQ and monitoring |
| `docker compose --profile app up -d --build` | the same plus API and web shop |
| `docker compose --profile ci up -d --build` | the first line plus Jenkins |

| Address | What |
|---|---|
| http://localhost:8088 | Web shop |
| http://localhost:8080 | API |
| http://localhost:3000 | Grafana |
| http://localhost:9090 | Prometheus |
| http://localhost:15672 | RabbitMQ |

Every port can be changed in `.env`; see `.env.example`.

## How it works

**Web shop.** `frontend/shopsphere-web/Dockerfile` builds the pages with Node and serves
them with nginx. nginx also passes `/api` on to the API container. The browser sees a
single address, so CORS plays no role here. For daily frontend work `npm run dev` is
still the better choice, because it reloads after every change.

**Names.** Container, volume and network names start with the Compose project name.
For the normal start that is `shopsphere`, so all names and data stay as they were.
`docker compose -p other-name` with other ports creates an independent copy. The
infrastructure test (P4-T08) relies on that.

## Decisions

- **One file with profiles** instead of several files: one place to look.
- **Loki and Tempo have no login,** so their ports are open to this computer only.
- **Fixed image versions,** so that everybody runs the same.

## Known limits

- Local development only: simple passwords, no HTTPS, one instance of everything.
- Loki and Tempo images contain no shell, so Compose cannot check their health. The
  infrastructure test does.

## Out of scope

Kubernetes and cloud deployment (later phases).
