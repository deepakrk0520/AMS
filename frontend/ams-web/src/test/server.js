import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

/** The API address of a path, for handlers that a single test adds with server.use(...). */
export const url = (path) => `/api/v1${path}`

export const viewer = { id: 'u1', name: 'Vera', email: 'vera@example.com', role: 'VIEWER', active: true }
export const operator = { ...viewer, id: 'u2', name: 'Omar', email: 'omar@example.com', role: 'OPERATOR' }
export const admin = { ...viewer, id: 'u3', name: 'Root', email: 'root@example.com', role: 'ADMIN' }

export const shopApi = {
  id: 's1', name: 'shopsphere-api', description: 'The shop', owner: 'Shop team',
  depends_on: ['postgres'], health_url: 'http://api:8080/actuator/health', status: 'DOWN', last_checked_at: '2026-12-31T10:00:00Z',
}

export const incident = {
  id: 'i1', title: 'Payments fail', description: '', severity: 'CRITICAL', status: 'OPEN',
  service: { id: 's1', name: 'shopsphere-api' }, assignee: null,
  created_at: '2026-12-31T10:00:00Z', resolved_at: null, analyses: [], ticket: null,
  alerts: [{
    id: 'al1', name: 'PaymentProviderFailing', summary: 'Payments are failing', severity: 'CRITICAL', status: 'FIRING',
    labels: {}, starts_at: '2026-12-31T09:59:00Z', ends_at: null,
  }],
}

export const analysis = {
  id: 'an1', model: 'test-model', created_at: '2026-12-31T10:05:00Z', summary: 'The payment provider is down',
  evidence: ['All payments fail since 09:58'], next_steps: ['Call the provider'], sources: ['Runbook: Payments fail'], warnings: [],
  causal_chain: ['The provider is down', 'Payments fail'],
  possible_causes: [{ cause: 'Wrong password', confidence: 0.1 }, { cause: 'Provider outage', confidence: 0.85 }],
}

export const action = {
  id: 'ac1', title: 'Restart the API', reason: 'It may free the connections', risk: 'MEDIUM', status: 'PENDING',
  kind: 'RESTART', ai_risk: 'LOW', score: 30, risk_reasons: ['Restart: 30 points'], approver: 'OPERATOR',
  expires_at: '2026-12-31T14:06:00Z',
  created_at: '2026-12-31T10:06:00Z', incident: { id: 'i1', title: 'Payments fail' },
  decided_by: null, decided_at: null, comment: '', command: null, remediation: null,
}

export const rootCause = {
  suspects: [], pattern: { alerts: ['PaymentProviderFailing'], earlier_occurrences: 0, last_occurrence: null, average_minutes: null },
}

export const timelineEntry = (action, details = {}, actor = 'omar@example.com') => ({
  id: `${action}-${JSON.stringify(details)}`, actor, action, details, entity_id: 'i1', created_at: '2026-12-31T10:00:00Z',
})

export const pageOf = (...items) => ({ items, total: items.length })

export const apiError = (status, detail) => HttpResponse.json({ detail }, { status })

/** Plays the API for the tests: one service with one open incident. */
export const server = setupServer(
  http.get(url('/incidents'), ({ request }) => {
    const status = new URL(request.url).searchParams.get('status')
    return HttpResponse.json(!status || status === 'OPEN' ? pageOf(incident) : pageOf())
  }),
  http.get(url('/incidents/i1'), () => HttpResponse.json(incident)),
  http.get(url('/incidents/i1/timeline'), () =>
    HttpResponse.json([timelineEntry('incident.opened', { title: 'Payments fail', severity: 'CRITICAL' }, 'alertmanager')])),
  http.get(url('/incidents/i1/root-cause'), () => HttpResponse.json(rootCause)),
  http.get(url('/services'), () => HttpResponse.json(pageOf(shopApi))),
  http.get(url('/services/s1'), () => HttpResponse.json(shopApi)),
  http.get(url('/services/s1/health-checks'), () =>
    HttpResponse.json(pageOf({ created_at: '2026-12-31T10:00:00Z', status: 'DOWN', duration_ms: 12, detail: 'HTTP 503' }))),
  http.get(url('/actions'), () => HttpResponse.json(pageOf(action))),
  http.get(url('/notifications'), () => HttpResponse.json(pageOf())),
)
