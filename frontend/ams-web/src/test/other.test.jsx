import { act, screen, waitForElementToBeRemoved } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { afterEach, expect, test, vi } from 'vitest'
import { openAppAs } from './renderApp.jsx'
import { action, admin, analysis, incident, operator, pageOf, server, shopApi, timelineEntry, url, viewer } from './server.js'

afterEach(() => vi.useRealTimers())

test.each([['Approve', 'APPROVED'], ['Reject', 'REJECTED']])('%s sends the decision with its comment', async (button, status) => {
  let decision
  server.use(
    http.get(url('/actions'), () => HttpResponse.json(decision ? pageOf() : pageOf(action))),
    http.post(url('/actions/ac1/decision'), async ({ request }) => {
      decision = await request.json()
      return HttpResponse.json(action)
    }),
  )
  const user = openAppAs(operator, '/approvals')
  await user.type(await screen.findByLabelText('Comment (optional)'), 'I checked it')
  await user.click(screen.getByRole('button', { name: button }))
  expect(await screen.findByText(/No actions here/)).toBeVisible()
  expect(decision).toEqual({ status, comment: 'I checked it' })
})

test('viewers can read proposed actions but not decide', async () => {
  openAppAs(viewer, '/incidents/i1/actions')
  expect(await screen.findByRole('heading', { name: 'Restart the API' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Approve' })).not.toBeInTheDocument()
})

test('a decided action shows who decided', async () => {
  const decided = { ...action, status: 'REJECTED', decided_by: 'omar@example.com', decided_at: '2026-12-31T11:00:00Z', comment: 'No' }
  server.use(http.get(url('/actions'), () => HttpResponse.json(pageOf(decided))))
  openAppAs(operator, '/approvals?status=REJECTED')
  expect(await screen.findByText(/Decided by omar@example.com/)).toHaveTextContent('No')
  expect(screen.queryByRole('button', { name: 'Approve' })).not.toBeInTheDocument()
})

test('an operator checks a service at once', async () => {
  let status = 'DOWN'
  server.use(
    http.get(url('/services/s1'), () => HttpResponse.json({ ...shopApi, status })),
    http.get(url('/services/s1/health-checks'), () => HttpResponse.json(pageOf())),
    http.post(url('/services/s1/health-checks'), () => {
      status = 'UP'
      return HttpResponse.json({}, { status: 201 })
    }),
  )
  const user = openAppAs(operator, '/services/s1')
  await user.click(await screen.findByRole('button', { name: 'Check now' }))
  expect(await screen.findByText('Up')).toBeVisible()
  expect(screen.queryByText('Edit or delete service')).not.toBeInTheDocument()
})

test('an admin adds a service', async () => {
  server.use(http.post(url('/services'), async ({ request }) => {
    expect(await request.json()).toEqual({ name: 'redis', owner: '', description: '', health_url: null })
    return HttpResponse.json(shopApi, { status: 201 })
  }))
  const user = openAppAs(admin, '/services')
  await user.click(await screen.findByText('Add service'))
  await user.type(screen.getByLabelText(/^Name/), 'redis')
  await user.click(screen.getByRole('button', { name: 'Save service' }))
  expect(await screen.findByRole('heading', { name: /shopsphere-api/ })).toBeVisible()
})

test('reading notifications clears the number in the menu', async () => {
  let readAt = null
  server.use(
    http.get(url('/notifications'), ({ request }) => {
      const unread = new URL(request.url).searchParams.get('unread')
      const notification = { id: 'n1', incident_id: 'i1', message: 'CRITICAL incident', created_at: '2026-12-31T10:00:00Z', read_at: readAt }
      return HttpResponse.json(unread && readAt ? pageOf() : pageOf(notification))
    }),
    http.post(url('/notifications/read'), () => {
      readAt = '2026-12-31T10:10:00Z'
      return new HttpResponse(null, { status: 204 })
    }),
  )
  const user = openAppAs(operator, '/notifications')
  expect(await screen.findByRole('link', { name: 'Notifications 1' })).toBeVisible()
  await user.click(await screen.findByRole('button', { name: 'Mark all as read' }))
  expect(await screen.findByRole('link', { name: 'Notifications' })).toBeVisible()
  expect(screen.queryByText('New')).not.toBeInTheDocument()
})

test('the audit log can be searched by person', async () => {
  server.use(http.get(url('/audit-logs'), ({ request }) => {
    const actor = new URL(request.url).searchParams.get('actor')
    return HttpResponse.json(actor === 'ai' ? pageOf(timelineEntry('incident.analysed', { summary: 'Done' }, 'ai')) : pageOf())
  }))
  const user = openAppAs(admin, '/audit')
  await user.type(await screen.findByLabelText(/^Who/), 'ai')
  await user.click(screen.getByRole('button', { name: 'Search' }))
  expect(await screen.findByText('summary: Done')).toBeVisible()
})

test('pages load new data by themselves', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true })
  openAppAs(operator, '/services')
  await screen.findByRole('link', { name: 'shopsphere-api' })
  server.use(http.get(url('/services'), () => HttpResponse.json(pageOf({ ...shopApi, name: 'redis' }))))
  await act(() => vi.advanceTimersByTimeAsync(30_000))
  expect(await screen.findByRole('link', { name: 'redis' })).toBeVisible()
})

test('an admin sends a failed message again', async () => {
  let status = 'FAILED'
  const delivery = () => ({
    id: 'd1', channel: 'chat', incident_id: 'i1', event: 'incident.opened', status, attempts: 1, error: 'HTTP 404',
    created_at: '2026-12-31T10:00:00Z',
  })
  server.use(
    http.get(url('/integrations'), () => HttpResponse.json([{ name: 'chat', pending: 0, failed: 1 }])),
    http.get(url('/integrations/deliveries'), () => HttpResponse.json(pageOf(delivery()))),
    http.post(url('/integrations/deliveries/d1/retry'), () => {
      status = 'PENDING'
      return HttpResponse.json(delivery())
    }),
  )
  const user = openAppAs(admin, '/integrations')
  expect(await screen.findByText('chat: 0 waiting, 1 failed')).toBeVisible()
  expect(screen.getByText('HTTP 404')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Try again' }))
  await waitForElementToBeRemoved(() => screen.queryByRole('button', { name: 'Try again' }))
})

test('an incident shows its ticket', async () => {
  server.use(http.get(url('/incidents/i1'), () => HttpResponse.json({ ...incident, ticket: { number: 'INC0010023' } })))
  openAppAs(viewer, '/incidents/i1')
  expect(await screen.findByText(/ServiceNow INC0010023/)).toBeVisible()
})

test('only an admin can approve a high risk', async () => {
  const risky = { ...action, risk: 'HIGH', score: 80, approver: 'ADMIN' }
  server.use(http.get(url('/actions'), () => HttpResponse.json(pageOf(risky))))
  openAppAs(operator, '/approvals')
  expect(await screen.findByText(/Only an admin can approve/)).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Approve' })).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Reject' })).toBeVisible()
})

test('a blocked action has no buttons', async () => {
  const blocked = { ...action, status: 'BLOCKED', risk_reasons: ['Forbidden: it deletes a database or its data'] }
  server.use(http.get(url('/actions'), () => HttpResponse.json(pageOf(blocked))))
  openAppAs(admin, '/approvals?status=BLOCKED')
  expect(await screen.findByText(/Nobody can approve it here/)).toBeVisible()
  expect(screen.getByText(/it deletes a database/)).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Approve' })).not.toBeInTheDocument()
})

test('warnings of the guardrails are shown with the analysis', async () => {
  const suspicious = { ...analysis, warnings: ['A log line contains orders to an AI.'] }
  server.use(http.get(url('/incidents/i1'), () => HttpResponse.json({ ...incident, analyses: [suspicious] })))
  openAppAs(viewer, '/incidents/i1/diagnosis')
  expect(await screen.findByText(/contains orders to an AI/)).toBeVisible()
})
