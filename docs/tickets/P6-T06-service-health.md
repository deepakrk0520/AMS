# P6-T06 - Service Health Dashboard

## Goal

See which systems are running, and manage the list of systems.

## Delivered

- Table of all services with status, owner and time of the last check. It can be filtered by status.
- Page for one service: the last 20 health checks and the latest incidents.
- "Check now" for operators.
- Forms to add, change and delete services for admins.

## How it works

The worker checks each health URL every minute (P5-T09), and the page loads the result every 30
seconds. "Unknown" means that a service has no health URL or was not checked yet.

A new installation has an empty list. The first alert of a service adds it. To watch the shop's API
from the start, add it as an admin:

| Field | Value |
|---|---|
| Name | `shopsphere-api` |
| Health URL | `http://api:8080/actuator/health` |

The name must be the same as in the alerts (P5-T05).

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/other.test.jsx -t service
```

## Known limits

- The page shows at most 100 services.
- No chart of the uptime.
