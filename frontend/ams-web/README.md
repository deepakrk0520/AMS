# ams-web

React (JavaScript) + Vite frontend for AI AMS: incidents, services, AI diagnosis, approvals,
notifications and the audit log. It is built like the web shop (`frontend/shopsphere-web`). New to
React? Read the shop's [React guide](../shopsphere-web/docs/react-guide.md) first.

## Run

With Docker, from the repository root (the first start needs the secrets from
[P5-T10](../../docs/tickets/P5-T10-testing-docs-docker.md)):

```bash
docker compose --profile ams up -d --build     # http://localhost:8089
```

For development:

```bash
npm install
npm run dev      # http://localhost:5174, needs the AMS API on port 8000
npm test         # needs no API
npm run build
```

Users are created on the command line or by an admin, see
[P5-T03](../../docs/tickets/P5-T03-authentication.md).

## Structure

```
src/
  App.jsx      all routes
  pages/       one component per URL (incident/ holds the tabs of an incident)
  components/  building blocks for the pages
  hooks/       useFetch (load data), useAction (save and delete)
  context/     AuthContext (who is signed in)
  routes/      which role may open which page
  services/    every request to the API
  utils/       dates, timeline texts, links to Grafana
  test/        tests
```

A page is always built the same way:

1. `useFetch` loads the data. With `refreshSeconds: 30` it loads again every 30 seconds.
2. While there is no data, the page shows `<LoadingOrError>`.
3. `useAction` runs what a button or form does, and holds the error if it fails.
