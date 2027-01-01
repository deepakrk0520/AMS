import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { afterEach, expect, test, vi } from 'vitest'
import { userManager } from '../services/session.js'
import { openApp, openAppAs } from './renderApp.jsx'
import { admin, apiError, customer, emptyCart, server, url } from './server.js'

// The login itself happens on the pages of Keycloak. tests/infrastructure tries it with the real one.
const KEYCLOAK = 'http://localhost:3000/realms/shopsphere'

afterEach(() => vi.restoreAllMocks())

const main = () => within(screen.getByRole('main'))

test('a page that needs a login leads to Keycloak and remembers where to return', async () => {
  const signIn = vi.spyOn(userManager, 'signinRedirect').mockResolvedValue()
  const user = openApp('/orders?page=2')

  expect(await screen.findByRole('heading', { name: 'Please log in' })).toBeVisible()
  await user.click(main().getByRole('button', { name: 'Log in' }))
  expect(signIn).toHaveBeenCalledWith({ state: '/orders?page=2' })
})

test('signing up opens the registration of Keycloak', async () => {
  const signIn = vi.spyOn(userManager, 'signinRedirect').mockResolvedValue()
  const user = openApp('/')
  await user.click(await screen.findByRole('button', { name: 'Sign up' }))
  expect(signIn).toHaveBeenCalledWith({ state: '/', prompt: 'create' })
})

test('logging out also ends the session at Keycloak', async () => {
  const signOut = vi.spyOn(userManager, 'signoutRedirect').mockResolvedValue()
  const user = openAppAs(customer, '/')
  await user.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(signOut).toHaveBeenCalled()
})

test('an old token is exchanged once, even for several requests', async () => {
  const refreshTokens = []
  const tokens = []
  server.use(
    http.get(`${KEYCLOAK}/.well-known/openid-configuration`, () =>
      HttpResponse.json({ issuer: KEYCLOAK, token_endpoint: `${KEYCLOAK}/token` })),
    http.post(`${KEYCLOAK}/token`, async ({ request }) => {
      refreshTokens.push(new URLSearchParams(await request.text()).get('refresh_token'))
      return HttpResponse.json({ access_token: 'new-token', refresh_token: 'refresh-2', token_type: 'Bearer', expires_in: 300 })
    }),
    http.get(url('/cart'), ({ request }) => {
      tokens.push(request.headers.get('Authorization'))
      return HttpResponse.json(emptyCart)
    }),
  )
  openAppAs(customer, '/account', 10) // loads the cart, the profile and the addresses

  expect(await screen.findByText('1 Main Street', { exact: false })).toBeVisible()
  expect(refreshTokens).toEqual(['refresh-1'])
  expect(tokens).toEqual(['Bearer new-token'])
})

test('without a valid session, the shop asks for a new login', async () => {
  server.use(http.get(url('/orders'), () => apiError(401, 'Authentication is required')))
  openAppAs(customer, '/orders')
  expect(await screen.findByRole('heading', { name: 'Please log in' })).toBeVisible()
})

test('only admins see the admin pages', async () => {
  openAppAs(customer, '/admin/categories')
  expect(await screen.findByRole('heading', { name: /Page not found/ })).toBeVisible()
  expect(screen.queryByRole('link', { name: 'Admin' })).not.toBeInTheDocument()
})

test('admins see the admin pages', async () => {
  openAppAs(admin, '/admin/categories')
  expect(await screen.findByRole('heading', { name: 'Categories' })).toBeVisible()
})
