# P5-T06 - Alert Ingestion and Incident Lifecycle

## Goal

A problem in ShopSphere becomes an incident in AMS without anybody doing anything.

## How it works

```
Prometheus -> Alertmanager -> POST /api/v1/alerts/webhook -> AMS incident
```

1. A rule in `infrastructure/prometheus/alerts.yml` fires. Each rule now has a label
   `service`.
2. Alertmanager (new, `infrastructure/alertmanager/`) collects alerts for a few seconds, sends
   them to AMS, and tries again if AMS does not answer.
3. AMS stores the alert and finds or opens the incident.
4. When the alert ends, Alertmanager reports that as well.

| Event | Result |
|---|---|
| First alert of a service | New incident with status `OPEN` |
| Another alert of the same service | Joins the active incident; its severity can rise |
| The last alert ends | The incident becomes `RESOLVED` |
| The problem returns later | New incident |

A person closes the incident after looking at it.

**Why one active incident per service?** One cause often raises several alerts. A failing payment
provider, for example, also raises the error rate. That is one problem, not two.

**Repeated and simultaneous messages.** Alertmanager repeats itself. AMS recognises an alert by
its fingerprint and start time. While an alert is handled, its service is locked in the database.
Two alerts at the same moment therefore cannot open two incidents.

## Try it

Start both parts, then cause a failure (P4-T07):

```bash
docker compose --profile app --profile ams up -d --build
node --env-file=.env scripts/simulate.mjs traffic 5
node --env-file=.env scripts/simulate.mjs fault PAYMENT_OUTAGE 180   # second terminal
```

The incident appears after about two minutes.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_alerts.py
```

The infrastructure test (P4-T08) goes the whole way with a real failure.

## Decisions

- **Webhook instead of RabbitMQ.** ADR-002 plans RabbitMQ for events of the shop. Alerts come
  from Prometheus, and the webhook is Alertmanager's own way. The shop does not notice it.

## Known limits

- Two different problems of one service at the same time share an incident.
- Without `--profile ams`, Prometheus logs that it cannot reach Alertmanager. That is harmless.

## Later changes

Since Phase 11, other monitoring systems can report alerts as well ([P11-T03](P11-T03-external-monitoring.md)).
