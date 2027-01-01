import { cleanup, screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openAppAs } from './renderApp.jsx'
import { customer, detailsOf, pageOf, paidOrder, server, url } from './server.js'

test('the order list links to the details', async () => {
  server.use(http.get(url('/orders'), () => HttpResponse.json(pageOf(paidOrder))))
  const user = openAppAs(customer, '/orders')

  await user.click(await screen.findByRole('link', { name: 'Headphones' }))

  expect(await screen.findByText('2 × Headphones')).toBeVisible()
  expect(await screen.findByText('CAPTURED (sim_1)')).toBeVisible()
  expect(screen.getByRole('list', { name: 'Order progress' })).toBeVisible()
})

test('a paid order can be cancelled', async () => {
  const cancelled = { ...paidOrder, status: 'CANCELLED' }
  server.use(
    http.post(url('/orders/o1/cancel'), () => {
      server.use(
        http.get(url('/orders/o1/details'), () => HttpResponse.json(detailsOf(cancelled))),
      )
      return HttpResponse.json(cancelled)
    }),
  )
  const user = openAppAs(customer, '/orders/o1')

  await user.click(await screen.findByRole('button', { name: 'Cancel order' }))

  expect(await screen.findByText('The money is on its way back to you')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Cancel order' })).not.toBeInTheDocument()
})

test('a returned payment is shown, and a missing one does not break the page', async () => {
  const details = detailsOf({ ...paidOrder, status: 'CANCELLED' }, { status: 'REFUNDED', reference: 'sim_1' })
  server.use(http.get(url('/orders/o1/details'), () => HttpResponse.json(details)))
  openAppAs(customer, '/orders/o1')
  expect(await screen.findByText('REFUNDED (sim_1)')).toBeVisible()

  cleanup()
  server.use(http.get(url('/orders/o1/details'), () => HttpResponse.json(detailsOf(paidOrder, null))))
  openAppAs(customer, '/orders/o1')
  expect(await screen.findByText('Not available at the moment')).toBeVisible()
})

test('a shipped order cannot be cancelled', async () => {
  server.use(http.get(url('/orders/o1/details'), () => HttpResponse.json(detailsOf({ ...paidOrder, status: 'SHIPPED' }))))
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
