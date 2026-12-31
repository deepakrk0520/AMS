import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openAppAs } from './renderApp.jsx'
import { customer, pageOf, paidOrder, server, url } from './server.js'

test('the order list links to the details', async () => {
  server.use(http.get(url('/orders'), () => HttpResponse.json(pageOf(paidOrder))))
  const user = openAppAs(customer, '/orders')

  await user.click(await screen.findByRole('link', { name: 'Headphones' }))

  expect(await screen.findByText('2 × Headphones')).toBeVisible()
  expect(await screen.findByText('CAPTURED (sim_1)')).toBeVisible()
  expect(screen.getByRole('list', { name: 'Order progress' })).toBeVisible()
})

test('a paid order can be cancelled', async () => {
  server.use(
    http.post(url('/orders/o1/cancel'), () => {
      server.use(
        http.get(url('/orders/o1/payment'), () => HttpResponse.json({ status: 'REFUNDED', reference: 'sim_1' })),
      )
      return HttpResponse.json({ ...paidOrder, status: 'CANCELLED' })
    }),
  )
  const user = openAppAs(customer, '/orders/o1')

  await user.click(await screen.findByRole('button', { name: 'Cancel order' }))

  expect(await screen.findByText('REFUNDED (sim_1)')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Cancel order' })).not.toBeInTheDocument()
})

test('a shipped order cannot be cancelled', async () => {
  server.use(http.get(url('/orders/o1'), () => HttpResponse.json({ ...paidOrder, status: 'SHIPPED' })))
  openAppAs(customer, '/orders/o1')

  expect(await screen.findByRole('list', { name: 'Order progress' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Cancel order' })).not.toBeInTheDocument()
})

test('saving the profile updates the name in the header', async () => {
  let profile = { ...customer, phone: null }
  server.use(
    http.get(url('/customers/me'), () => HttpResponse.json(profile)),
    http.put(url('/customers/me'), async ({ request }) => {
      profile = { ...profile, ...(await request.json()) }
      server.use(http.get(url('/auth/me'), () => HttpResponse.json(profile)))
      return HttpResponse.json(profile)
    }),
  )
  const user = openAppAs(customer, '/account')

  const firstName = await screen.findByLabelText('First name')
  await user.clear(firstName)
  await user.type(firstName, 'Augusta')
  await user.click(screen.getByRole('button', { name: 'Save profile' }))

  expect(await screen.findByRole('status')).toHaveTextContent('Profile saved.')
  expect(screen.getByRole('link', { name: 'Augusta' })).toBeVisible()
})
