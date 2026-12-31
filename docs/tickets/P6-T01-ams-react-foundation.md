# P6-T01 - AMS React Application Foundation

## Goal

A React application for AMS that works like the web shop's, so that there is only one style to learn.

## Delivered

- New application `frontend/ams-web` with React 19, React Router 7 and Vite.
- Menu, layout, and shared building blocks.
- An nginx container, `ams-web`.

## Pages

| Path | Page | Who |
|---|---|---|
| `/login` | Log in | signed out |
| `/` | Dashboard | signed in |
| `/incidents`, `/incidents/new` | Incident list, new incident | signed in, OPERATOR |
| `/incidents/:id` | Incident with four tabs | signed in |
| `/services`, `/services/:id` | Services | signed in |
| `/approvals` | Proposed actions | signed in |
| `/notifications` | Own notifications | signed in |
| `/audit` | Audit log | ADMIN |

## How it works

- `useFetch` and `useAction` come from the shop (P3-T01), with two additions:
  - `useFetch` can load again by itself: `{ refreshSeconds: 30 }`. If that fails, the old data stays
    visible together with the error.
  - `useAction` also passes on which button of a form was clicked.
- Filters and page numbers are kept in the URL, so a filtered list can be bookmarked or sent to a
  colleague.
- `Badge` gives every status, severity and risk its colour in one place.

## Decisions

- **A separate application, not a part of the shop.** AMS and the shop are separate systems (ADR-003)
  with separate users. The price is that some small components exist twice.
- **No address of the API in the code.** Vite and nginx pass `/api` on to the AMS API. For the browser
  everything comes from one address, so the API needs no CORS settings.
- **Loading every 30 seconds instead of a permanent connection.** It is simple, and Prometheus itself
  needs longer than that to notice a problem.

## Verify

```bash
cd frontend/ams-web
npm install
npm test
```

## Out of scope

Dark mode and translations.

## Later changes

`ErrorBoundary` shows a message instead of a blank page when a page crashes.
