# AMS API

Base address: `http://localhost:8000/api/v1`. The complete, always current description is at
http://localhost:8000/docs.

**Who may call it?** *Viewer* means everybody who is signed in. *Operator* and *admin* are higher roles. Three programs have keys of their own, which open nothing else.

### Login and users ([P5-T03](../tickets/P5-T03-authentication.md))

| Method | Path | Access |
|---|---|---|
| GET | `/health` | public |
| POST | `/auth/login` (form with `username` and `password`) | public |
| POST | `/auth/logout` (ends all sessions) | viewer |
| GET | `/auth/me` | viewer |
| GET, POST | `/users` | admin |
| PATCH | `/users/{id}` | admin |

### Incidents ([P5-T04](../tickets/P5-T04-incident-management.md))

| Method | Path | Access |
|---|---|---|
| GET | `/incidents` | viewer |
| POST | `/incidents` | operator |
| GET | `/incidents/{id}` (with alerts and analyses) | viewer |
| PATCH | `/incidents/{id}` | operator |
| POST | `/incidents/{id}/status` | operator |
| POST | `/incidents/{id}/comments` | operator |
| GET | `/incidents/{id}/timeline` | viewer |
| GET | `/incidents/{id}/root-cause` ([hints without AI](../tickets/P13-T01-root-cause-analysis.md)) | viewer |

### Actions and repairs ([P12-T07](../tickets/P12-T07-human-approval.md), [P13-T09](../tickets/P13-T09-audit-reporting.md))

| Method | Path | Access |
|---|---|---|
| GET | `/actions` | viewer |
| POST | `/actions/{id}/decision` (an approval starts the repair) | operator; admin for higher risks |
| GET | `/remediations` | viewer |
| GET | `/remediations/report` (last 30 days) | viewer |

### Services ([P5-T05](../tickets/P5-T05-service-monitoring.md))

| Method | Path | Access |
|---|---|---|
| GET | `/services` | viewer |
| POST | `/services` | admin |
| GET | `/services/{id}` | viewer |
| PUT, DELETE | `/services/{id}` | admin |
| GET | `/services/{id}/health-checks` | viewer |
| POST | `/services/{id}/health-checks` (checks now) | operator |

### Audit and notifications ([P5-T08](../tickets/P5-T08-audit-notifications.md))

| Method | Path | Access |
|---|---|---|
| GET | `/audit-logs` | admin |
| GET | `/notifications` (your own) | viewer |
| POST | `/notifications/read` | viewer |

### Integrations ([P11-T04](../tickets/P11-T04-notifications.md))

| Method | Path | Access |
|---|---|---|
| GET | `/integrations` | admin |
| GET | `/integrations/deliveries` | admin |
| POST | `/integrations/deliveries/{id}/retry` | admin |

### For programs

| Method | Path | Key |
|---|---|---|
| POST | `/alerts/webhook` | Alertmanager |
| POST | `/monitoring/grafana` | Monitoring |
| POST | `/monitoring/events` ([P11-T03](../tickets/P11-T03-external-monitoring.md)) | Monitoring |
| GET | `/ai/incidents` | AI backend |
| GET | `/ai/incidents/finished` | AI backend |
| GET | `/ai/incidents/{id}/context` | AI backend |
| POST | `/ai/incidents/{id}/investigation` (analysis and actions together) | AI backend |
| POST | `/ai/incidents/{id}/analyses` | AI backend |
| POST | `/ai/incidents/{id}/actions` | AI backend |

A test compares this page with the application, so no endpoint can be missing.

## Example

```bash
TOKEN=$(curl -s localhost:8000/api/v1/auth/login \
  -d username=you@example.com --data-urlencode 'password=<your password>' | jq -r .access_token)
curl -s -H "Authorization: Bearer $TOKEN" 'localhost:8000/api/v1/incidents?status=OPEN' | jq
```

| Status | Meaning |
|---|---|
| 401 | Not signed in, token expired, or wrong key |
| 403 | The role does not allow it |
| 404 | Not found |
| 409 | Not possible in the current state |
| 422 | Wrong input; the answer names the fields |
| 429 | Too many failed logins |

## The API of the AI backend

`http://localhost:8001`, with the header `X-API-Key` (`AMS_AI_API_KEY`).

| Method | Path | |
|---|---|---|
| GET | `/api/v1/health` | public |
| POST | `/api/v1/incidents/{id}/analyses` | Investigates at once. Costs money |
| GET | `/api/v1/usage` | What the language model has cost ([P15-T09](../tickets/P15-T09-cost-monitoring.md)) |
| GET | `/metrics` | For Prometheus |
