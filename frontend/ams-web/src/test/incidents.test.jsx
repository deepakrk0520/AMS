import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openAppAs } from './renderApp.jsx'
import { analysis, apiError, incident, operator, server, timelineEntry, url } from './server.js'

test('the dashboard counts what needs attention', async () => {
  openAppAs(operator, '/')
  expect(await screen.findByRole('link', { name: '1 Open incidents' })).toBeVisible()
  expect(screen.getByRole('link', { name: '0 Being investigated' })).toBeVisible()
  expect(screen.getByRole('link', { name: '1 Services down' })).toBeVisible()
  expect(screen.getByRole('link', { name: '1 Waiting for approval' })).toBeVisible()
  expect(screen.getByRole('link', { name: 'Payments fail' })).toBeVisible()
})

test('incidents can be filtered', async () => {
  const user = openAppAs(operator, '/incidents')
  await screen.findByRole('link', { name: 'Payments fail' })
  await user.selectOptions(screen.getByLabelText('Status'), 'Closed')
  expect(await screen.findByText('No incidents.')).toBeVisible()
})

test('the next page asks for the next rows', async () => {
  server.use(http.get(url('/incidents'), ({ request }) => {
    const second = new URL(request.url).searchParams.get('offset') === '20'
    return HttpResponse.json({ items: [{ ...incident, title: second ? 'Old one' : 'New one' }], total: 21 })
  }))
  const user = openAppAs(operator, '/incidents')
  await user.click(await screen.findByRole('button', { name: 'Next' }))
  expect(await screen.findByRole('link', { name: 'Old one' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled()
})

test('an operator starts to investigate', async () => {
  let status = 'OPEN'
  server.use(
    http.get(url('/incidents/i1'), () => HttpResponse.json({ ...incident, status })),
    http.post(url('/incidents/i1/status'), async ({ request }) => {
      status = (await request.json()).status
      return HttpResponse.json({ ...incident, status })
    }),
  )
  const user = openAppAs(operator, '/incidents/i1')
  await user.click(await screen.findByRole('button', { name: 'Start investigating' }))
  expect(await screen.findByText('Investigating')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Start investigating' })).not.toBeInTheDocument()
})

test('an operator takes an incident', async () => {
  let assignee = null
  server.use(
    http.get(url('/incidents/i1'), () => HttpResponse.json({ ...incident, assignee })),
    http.patch(url('/incidents/i1'), async ({ request }) => {
      expect(await request.json()).toEqual({ assignee_id: 'u2' })
      assignee = { id: 'u2', name: 'Omar' }
      return HttpResponse.json(incident)
    }),
  )
  const user = openAppAs(operator, '/incidents/i1')
  await user.click(await screen.findByRole('button', { name: 'Assign to me' }))
  expect(await screen.findByRole('button', { name: 'Give back' })).toBeVisible()
})

test('a refused step shows the reason', async () => {
  server.use(http.post(url('/incidents/i1/status'), () => apiError(409, 'An incident cannot change from CLOSED to RESOLVED')))
  const user = openAppAs(operator, '/incidents/i1')
  await user.click(await screen.findByRole('button', { name: 'Resolve' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('cannot change from CLOSED')
})

test('a new incident opens after it was created', async () => {
  server.use(http.post(url('/incidents'), async ({ request }) => {
    expect(await request.json()).toEqual({ title: 'Slow', severity: 'INFO', description: '', service_id: 's1' })
    return HttpResponse.json(incident, { status: 201 })
  }))
  const user = openAppAs(operator, '/incidents/new')
  await user.type(await screen.findByLabelText('Title'), 'Slow')
  await user.selectOptions(screen.getByLabelText('Severity'), 'Info')
  await user.click(screen.getByRole('button', { name: 'Create incident' }))
  expect(await screen.findByRole('heading', { name: 'Payments fail' })).toBeVisible()
})

test('wrong input names the field', async () => {
  server.use(http.post(url('/incidents'), () => apiError(422, [{ loc: ['body', 'title'], msg: 'Too long' }])))
  const user = openAppAs(operator, '/incidents/new')
  await user.type(await screen.findByLabelText('Title'), 'x')
  await user.click(screen.getByRole('button', { name: 'Create incident' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('title: Too long')
})

test('the investigation shows the timeline and takes comments', async () => {
  const entries = [timelineEntry('alert.firing', { alert: 'PaymentProviderFailing', summary: 'Payments are failing' }, 'alertmanager')]
  server.use(
    http.get(url('/incidents/i1/timeline'), () => HttpResponse.json(entries)),
    http.post(url('/incidents/i1/comments'), async ({ request }) => {
      entries.push(timelineEntry('incident.commented', await request.json()))
      return new HttpResponse(null, { status: 204 })
    }),
  )
  const user = openAppAs(operator, '/incidents/i1/investigation')
  expect(await screen.findByText(/reported the alert PaymentProviderFailing/)).toBeVisible()
  expect(screen.getByText('HTTP 503')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Logs' })).toHaveAttribute(
    'href', `http://localhost:3000/d/shopsphere-logs?from=${Date.parse('2026-12-31T09:45:00Z')}&to=now`,
  )

  await user.type(screen.getByLabelText('Comment'), 'Called the provider')
  await user.click(screen.getByRole('button', { name: 'Add comment' }))
  expect(await screen.findByText('Called the provider', { selector: 'blockquote' })).toBeVisible()
  expect(screen.getByLabelText('Comment')).toHaveValue('')
})

test('the diagnosis lists the most likely cause first', async () => {
  server.use(http.get(url('/incidents/i1'), () => HttpResponse.json({ ...incident, analyses: [analysis] })))
  openAppAs(operator, '/incidents/i1/diagnosis')
  const card = within(await screen.findByRole('article'))
  expect(card.getByRole('heading', { name: 'The payment provider is down' })).toBeVisible()
  expect(card.getAllByRole('listitem')[0]).toHaveTextContent('Provider outage85 %')
  expect(card.getByText('Call the provider')).toBeVisible()
})

test('without an analysis the diagnosis says so', async () => {
  openAppAs(operator, '/incidents/i1/diagnosis')
  expect(await screen.findByText(/No analysis yet/)).toBeVisible()
})

test('a failed refresh keeps the page and shows the problem', async () => {
  const user = openAppAs(operator, '/incidents')
  await screen.findByRole('link', { name: 'Payments fail' })
  server.use(http.get(url('/incidents'), () => apiError(500, 'x')))
  await user.selectOptions(screen.getByLabelText('Severity'), 'Info')
  expect(await screen.findByRole('alert')).toHaveTextContent('The server had a problem')
  expect(screen.getByRole('link', { name: 'Payments fail' })).toBeVisible()
})

test('an unknown incident shows the message of the API', async () => {
  server.use(http.get(url('/incidents/nope'), () => apiError(404, 'Incident nope was not found')))
  openAppAs(operator, '/incidents/nope')
  expect(await screen.findByRole('alert')).toHaveTextContent('Incident nope was not found')
})
