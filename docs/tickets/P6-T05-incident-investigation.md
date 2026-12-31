# P6-T05 - Incident Investigation View

## Goal

Put everything that helps to find the cause on one page.

## Delivered

The tab "Investigation" of an incident shows:

| Part | Answers |
|---|---|
| Timeline with comments | What happened, and what has been tried? |
| Links to Grafana | What do logs, performance and infrastructure look like? |
| Latest health checks | Does the service answer now? |
| Other incidents of the service | Did this happen before? |

## How it works

- `utils/describeEvent.js` turns entries of the audit log into sentences, for example "alertmanager
  reported the alert RedisDown".
- The Grafana links already contain the time: from 15 minutes before the incident until its end, or
  until now. See `utils/grafana.js`.
- The address of Grafana is `VITE_GRAFANA_URL`. Docker Compose sets it when the image is built.

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/incidents.test.jsx -t investigation
```

## Known limits

- Logs and charts open in Grafana; they are not part of the page.
- Comments cannot be changed or deleted, because they belong to the audit log.
