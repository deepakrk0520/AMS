import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openApp, openAppAs } from './renderApp.jsx'
import { admin, apiError, operator, server, url, viewer } from './server.js'

async function logIn(user) {
  await user.type(await screen.findByLabelText('Email'), 'omar@example.com')
  await user.type(screen.getByLabelText('Password'), 'long secret pass')
  await user.click(screen.getByRole('button', { name: 'Log in' }))
}

test('logging in leads to the page that was asked for', async () => {
  server.use(
    http.post(url('/auth/login'), async ({ request }) => {
      expect(Object.fromEntries(await request.formData())).toEqual({
        username: 'omar@example.com', password: 'long secret pass',
      })
      return HttpResponse.json({ access_token: 'jwt', token_type: 'bearer' })
    }),
    http.get(url('/auth/me'), ({ request }) => {
      expect(request.headers.get('Authorization')).toBe('Bearer jwt')
      return HttpResponse.json(operator)
    }),
  )
  await logIn(openApp('/services'))
  expect(await screen.findByRole('heading', { name: 'Services' })).toBeVisible()
  expect(screen.getByText('Omar')).toBeVisible()
})

test('a wrong password shows the message of the API', async () => {
  server.use(http.post(url('/auth/login'), () => apiError(401, 'Wrong email or password')))
  await logIn(openApp('/login'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Wrong email or password')
})

test('logging out leads to the login page', async () => {
  const user = openAppAs(operator, '/')
  await user.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Log in to AI AMS' })).toBeVisible()
  expect(sessionStorage).toHaveLength(0)
})

test('an expired session asks for a new login', async () => {
  server.use(http.get(url('/services'), () => apiError(401, 'Invalid or expired token')))
  openAppAs(operator, '/services')
  expect(await screen.findByRole('heading', { name: 'Log in to AI AMS' })).toBeVisible()
})

test('viewers see no buttons that change something', async () => {
  openAppAs(viewer, '/incidents/i1')
  expect(await screen.findByRole('heading', { name: 'Payments fail' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Resolve' })).not.toBeInTheDocument()
  expect(screen.queryByText('Edit incident')).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Audit log' })).not.toBeInTheDocument()
})

test.each([[operator, '/audit'], [viewer, '/incidents/new']])('some pages need a higher role', async (account, path) => {
  openAppAs(account, path)
  expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeVisible()
})

test('admins see the audit log', async () => {
  server.use(http.get(url('/audit-logs'), () => HttpResponse.json({ items: [], total: 0 })))
  openAppAs(admin, '/audit')
  expect(await screen.findByRole('heading', { name: 'Audit log' })).toBeVisible()
})
