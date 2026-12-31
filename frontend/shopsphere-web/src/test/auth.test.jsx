import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openApp, openAppAs } from './renderApp.jsx'
import { admin, apiError, customer, server, url } from './server.js'

test('signing in returns the visitor to the page they wanted', async () => {
  server.use(
    http.post(url('/auth/login'), async ({ request }) => {
      expect(await request.json()).toEqual({ email: 'ada@example.com', password: 'secret-pass' })
      return HttpResponse.json({ accessToken: 'jwt', user: customer })
    }),
  )
  const user = openApp('/cart')

  await user.type(await screen.findByLabelText('Email'), 'ada@example.com')
  await user.type(screen.getByLabelText('Password'), 'secret-pass')
  await user.click(screen.getByRole('button', { name: 'Log in' }))

  expect(await screen.findByRole('heading', { name: 'Your cart is empty' })).toBeVisible()
  expect(screen.getByRole('link', { name: 'Ada' })).toBeVisible()
})

test('wrong credentials show the message of the backend', async () => {
  server.use(http.post(url('/auth/login'), () => apiError(401, 'Invalid credentials')))
  const user = openApp('/login')

  await user.type(screen.getByLabelText('Email'), 'ada@example.com')
  await user.type(screen.getByLabelText('Password'), 'wrong')
  await user.click(screen.getByRole('button', { name: 'Log in' }))

  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid credentials')
})

test('registration leads to the login page', async () => {
  server.use(http.post(url('/auth/register'), () => HttpResponse.json(customer, { status: 201 })))
  const user = openApp('/register')

  await user.type(screen.getByLabelText('First name'), 'Ada')
  await user.type(screen.getByLabelText('Last name'), 'Lovelace')
  await user.type(screen.getByLabelText('Email'), 'ada@example.com')
  await user.type(screen.getByLabelText(/Password/), 'secret-pass')
  await user.click(screen.getByRole('button', { name: 'Sign up' }))

  expect(await screen.findByRole('status')).toHaveTextContent('Account created')
})

test('logging out hides the account links', async () => {
  const user = openAppAs(customer, '/')
  await user.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeVisible()
  expect(screen.queryByRole('link', { name: 'Orders' })).not.toBeInTheDocument()
})

test('an expired session asks for a new login', async () => {
  server.use(http.get(url('/orders'), () => apiError(401, 'Authentication is required')))
  openAppAs(customer, '/orders')
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeVisible()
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
