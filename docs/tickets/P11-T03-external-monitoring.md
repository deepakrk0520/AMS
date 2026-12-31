# P11-T03 - External Monitoring Integration

## Goal

Prometheus is not the only system that notices problems. Others should be able to open incidents, too.

| Address | For |
|---|---|
| `POST /api/v1/alerts/webhook` | Alertmanager, as before |
| `POST /api/v1/monitoring/grafana` | Grafana: contact point of the type *webhook* |
| `POST /api/v1/monitoring/events` | Every other system, and scripts |

## Example

```bash
curl -X POST http://localhost:8000/api/v1/monitoring/events \
  -H "Authorization: Bearer $AMS_MONITORING_TOKEN" -H "Content-Type: application/json" \
  -d '{"key": "disk-full", "status": "firing", "service": "warehouse", "title": "Disk full", "severity": "critical"}'
```

The same request with `"status": "resolved"` ends the alert, and with it the incident.

## Decisions

- **Everything becomes an alert** (**Adapter**). The rules of [P5-T06](P5-T06-alert-ingestion.md) apply without a second copy: one active incident for each service, repetitions change nothing.
- **An own token.** If it becomes known, it can be changed without touching Alertmanager. Without `AMS_MONITORING_TOKEN`, both addresses refuse everything.
- **One simple format** instead of adapters for many products that we do not have and could not test. Most products let you write the message yourself.
- In Grafana, the alert needs the label `service`. Otherwise it is listed under "unknown".

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_integrations.py
```
