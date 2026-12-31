# P4-T04 - Grafana Dashboards

## Goal

See the state of the shop at a glance.

## Delivered

All dashboards are in the Grafana folder "ShopSphere" and link to each other.

| Dashboard | Answers |
|---|---|
| ShopSphere Overview (P1-T09) | How is the API doing? |
| ShopSphere Business | How many orders, how much revenue, how many declined cards? |
| ShopSphere Performance | What is slow, and why? (P4-T06) |
| ShopSphere Infrastructure | Are database, Redis and RabbitMQ healthy? |
| ShopSphere Logs | What do the logs say? (P4-T02) |

## How it works

Grafana loads everything from files at start; nothing has to be clicked together:

- `infrastructure/grafana/dashboards/*.json`: the dashboards
- `infrastructure/grafana/provisioning/datasources/`: Prometheus, Loki and Tempo

To change a dashboard, edit it in Grafana, export its JSON, and replace the file.
Changes made only in Grafana cannot be saved.

## Verify

Start the environment, create some traffic (P4-T07), then open http://localhost:3000. The
login is `GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD` from `.env`.

The infrastructure test runs every query of every dashboard.

## Known limits

- Amounts are shown in rupees, like in the web shop (see P3-T03).
- The database panels expect the database name `shopsphere`.
- The RabbitMQ panels stay empty until a later phase creates queues.
