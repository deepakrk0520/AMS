const BASE_URL = import.meta.env.VITE_GRAFANA_URL || 'http://localhost:3000'
const QUARTER_HOUR = 15 * 60 * 1000

/** Opens a dashboard from 15 minutes before the incident until its end, or until now. */
export function grafanaLink(dashboard, incident) {
  const from = Date.parse(incident.created_at) - QUARTER_HOUR
  const to = incident.resolved_at ? Date.parse(incident.resolved_at) : 'now'
  return `${BASE_URL}/d/${dashboard}?from=${from}&to=${to}`
}
