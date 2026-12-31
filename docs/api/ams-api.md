# AMS API

Base address: `http://localhost:8000/api/v1`. The complete, always current description is at
http://localhost:8000/docs.

| Area | Paths | Ticket |
|---|---|---|
| Login and users | `/auth/login`, `/auth/logout`, `/auth/me`, `/users` | [P5-T03](../tickets/P5-T03-authentication.md) |
| Incidents | `/incidents`, `/incidents/{id}/status`, `/comments`, `/timeline` | [P5-T04](../tickets/P5-T04-incident-management.md) |
| Services | `/services`, `/services/{id}/health-checks` | [P5-T05](../tickets/P5-T05-service-monitoring.md) |
| Alerts | `/alerts/webhook` (Alertmanager only) | [P5-T06](../tickets/P5-T06-alert-ingestion.md) |
| Proposed actions | `/actions`, `/actions/{id}/decision` | [P6-T08](../tickets/P6-T08-human-approval.md) |
| Root cause | `/incidents/{id}/root-cause` | [P13-T01](../tickets/P13-T01-root-cause-analysis.md) |
| Remediation | `/remediations`, `/remediations/report` | [P13-T09](../tickets/P13-T09-audit-reporting.md) |
| AI backend | `/ai/incidents`, `/context`, `/analyses`, `/actions` (AI backend only) | [P5-T07](../tickets/P5-T07-ai-integration-api.md) |
| Audit, notifications | `/audit-logs`, `/notifications` | [P5-T08](../tickets/P5-T08-audit-notifications.md) |
| Health | `/health` (public) | [P5-T01](../tickets/P5-T01-fastapi-foundation.md) |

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
