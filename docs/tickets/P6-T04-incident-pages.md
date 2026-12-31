# P6-T04 - Incident Listing and Details

## Goal

Find incidents, open one, and move it forward.

## Delivered

- List with filters for status and severity, 20 per page, newest first.
- Incident page with status, severity, service, assigned person, and its alerts.
- Buttons for the next possible steps, and to take an incident or give it back.
- Forms to create and edit an incident.

## How it works

| Status | Buttons |
|---|---|
| Open | Start investigating, Resolve |
| Being investigated | Resolve |
| Resolved | Reopen, Close |
| Closed | none |

The steps are a small table in `StatusButtons.jsx`. The API has the same rules (P5-T04) and has the
last word: if a colleague was faster, its answer appears under the buttons.

`IncidentLayout.jsx` loads the incident once and shows the part that all four tabs share. The tabs
receive the incident from it with `useOutletContext()`.

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/incidents.test.jsx
```

## Known limits

- People can assign an incident only to themselves, because only admins may read the list of users.
- No search by text.
