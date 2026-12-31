# P5-T05 - Service and Monitoring Management APIs

## Goal

Know which systems AMS watches, who owns them, and whether they are running.

## APIs

| Method | Path | Who |
|---|---|---|
| GET | `/services?status=`, `/services/{id}` | signed in |
| POST, PUT, DELETE | `/services`, `/services/{id}` | ADMIN |
| GET | `/services/{id}/health-checks` | signed in |
| POST | `/services/{id}/health-checks` (check now) | OPERATOR |

## How it works

A service has a name, a description, an owner and, if it has one, a health URL. The worker
calls every health URL once a minute (P5-T09):

| Answer | Status |
|---|---|
| 2xx within five seconds | `UP` |
| any other answer, or none | `DOWN` |
| no health URL | `UNKNOWN` |

Each check is stored with its duration for 30 days. A change of status goes into the audit log.

**The name matters.** It must equal the label `service` of the alerts. An alert for an unknown
service registers that service by itself; an admin can add the owner and URL later.

Useful health URLs inside Docker:

| Service | URL |
|---|---|
| `shopsphere-api` | `http://api:8080/actuator/health` |
| `rabbitmq` | `http://rabbitmq:15672/` |

PostgreSQL and Redis do not speak HTTP. Prometheus watches them (P4-T03).

## Decisions

- **A failed check does not open an incident.** Prometheus decides about alerts, so there is
  only one source for them.
- **A service with incidents cannot be deleted.** Its history would be lost.

## Verify

```bash
cd ai/ams-api
uv run pytest tests/test_services.py
```

## Out of scope

Editing Prometheus rules through AMS.

## Later changes

Phase 13 added `depends_on` ([P13-T01](P13-T01-root-cause-analysis.md)).
