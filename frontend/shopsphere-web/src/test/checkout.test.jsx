import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openAppAs } from './renderApp.jsx'
import { address, apiError, cartWith, customer, detailsOf, emptyCart, paidOrder, server, url } from './server.js'

test('cart quantities can be changed and items removed', async () => {
  server.use(
    http.get(url('/cart'), () => HttpResponse.json(cartWith(1))),
    http.put(url('/cart/items/p1'), async ({ request }) => HttpResponse.json(cartWith((await request.json()).quantity))),
    http.delete(url('/cart/items/p1'), () => HttpResponse.json(emptyCart)),
  )
  const user = openAppAs(customer, '/cart')

  await user.click(await screen.findByRole('button', { name: 'One more Headphones' }))
  expect(await screen.findByLabelText('Quantity of Headphones')).toHaveTextContent('2')

  await user.click(screen.getByRole('button', { name: 'Remove Headphones' }))
  expect(await screen.findByRole('heading', { name: 'Your cart is empty' })).toBeVisible()
})

test('a product that is no longer sold blocks the checkout', async () => {
  const cart = cartWith(1)
  cart.items[0].available = false
  server.use(http.get(url('/cart'), () => HttpResponse.json(cart)))
  openAppAs(customer, '/cart')

  expect(await screen.findByText('No longer available')).toBeVisible()
  expect(screen.queryByRole('link', { name: 'Go to checkout' })).not.toBeInTheDocument()
})

test('after a declined card, paying again uses the same idempotency key', async () => {
  const keys = []
  server.use(
    http.get(url('/cart'), () => HttpResponse.json(cartWith(2))),
    http.post(url('/checkout'), async ({ request }) => {
      keys.push(request.headers.get('Idempotency-Key'))
      const { addressId, paymentToken } = await request.json()
      expect(addressId).toBe('ad1')
      if (paymentToken === 'tok_declined') return apiError(402, 'Payment declined: card was declined')
      return HttpResponse.json(paidOrder, { status: 201 })
    }),
  )
  const user = openAppAs(customer, '/checkout')

  await user.click(await screen.findByLabelText('Test card: declined'))
  await user.click(screen.getByRole('button', { name: /^Pay/ }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Payment declined: card was declined')

  await user.click(screen.getByLabelText('Test card: payment succeeds'))
  await user.click(screen.getByRole('button', { name: /^Pay/ }))
  expect(await screen.findByText('Thank you! Your order has been placed.')).toBeVisible()
  expect(keys[0]).toBeTruthy()
  expect(keys[1]).toBe(keys[0])
})

test('a customer without an address enters one during checkout', async () => {
  const saved = []
  server.use(
    http.get(url('/cart'), () => HttpResponse.json(cartWith(1))),
    http.get(url('/customers/me/addresses'), () => HttpResponse.json(saved)),
    http.post(url('/customers/me/addresses'), async ({ request }) => {
      saved.push({ id: 'ad2', address: await request.json() })
      return HttpResponse.json(saved[0], { status: 201 })
    }),
  )
  const user = openAppAs(customer, '/checkout')

  await user.type(await screen.findByLabelText('Address line 1'), address.line1)
  await user.type(screen.getByLabelText('City'), address.city)
  await user.type(screen.getByLabelText('State'), address.state)
  await user.type(screen.getByLabelText('Postal code'), address.postalCode)
  await user.type(screen.getByLabelText('Country'), address.country)
  await user.click(screen.getByRole('button', { name: 'Save address' }))

  expect(await screen.findByLabelText(/1 Main Street, Pune/)).toBeChecked()
})

test('an order without payment shows that nothing was charged', async () => {
  server.use(http.get(url('/orders/o1/details'), () => HttpResponse.json(detailsOf({ ...paidOrder, status: 'PAYMENT_FAILED' }, null))))
  openAppAs(customer, '/orders/o1')

  expect(await screen.findByText('PAYMENT FAILED')).toBeVisible()
  expect(screen.getByText('Nothing was charged')).toBeVisible()
  expect(screen.queryByRole('list', { name: 'Order progress' })).not.toBeInTheDocument()
})
