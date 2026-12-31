# P6-T03 - AMS Dashboard

## Goal

Answer one question at a glance: does anything need attention right now?

## Delivered

- Four numbers: open incidents, incidents being investigated, services that are down, and actions
  waiting for approval. Each leads to the matching list. Numbers above zero are red.
- The five newest incidents nobody has started on, and the five newest being investigated.

## How it works

`Dashboard.jsx` asks the API four questions at the same time with `Promise.all` and waits for all
answers. It does so again every 30 seconds, so the page can stay open on a screen.

## Decisions

- **No special dashboard API.** The existing lists already return the total.
- **No charts.** Grafana shows measurements over time (P4-T05); AMS shows what has to be done.

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/incidents.test.jsx -t dashboard
```
