# P6-T09 - Audit History and Notifications

## Goal

Tell people what is new, and let admins see who did what.

## Delivered

**Notifications** (everyone, only their own)

- The menu shows the number of unread notifications.
- The page lists them, each with a link to its incident, and has a button to mark all as read.

**Audit log** (ADMIN)

- Table with time, person or system, action, and details, 20 per page.
- Search by the exact name of the actor: an email address, `alertmanager`, `ai`, `system` or
  `command line`.

The history of a single incident is its timeline (P6-T05), which everybody can read.

## How it works

`Layout.jsx` loads the unread number every 30 seconds. When somebody marks all as read, the page calls
`reloadUnread()`, which it gets from the layout, so the number disappears at once.

## Verify

```bash
cd frontend/ams-web
npx vitest run src/test/other.test.jsx
```

## Known limits

- No sound and no message outside of the page. Email and chat belong to Phase 11.
- Opening an incident does not mark its notification as read.
