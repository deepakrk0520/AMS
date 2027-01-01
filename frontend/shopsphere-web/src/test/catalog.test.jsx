import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openApp, openAppAs } from './renderApp.jsx'
import { apiError, cartWith, customer, headphones, pageOf, server, url } from './server.js'

test('search, category and sorting are sent to the backend', async () => {
  let query
  server.use(
    http.get(url('/products'), ({ request }) => {
      query = Object.fromEntries(new URL(request.url).searchParams)
      return HttpResponse.json(pageOf(headphones))
    }),
  )
  const user = openApp('/?page=3')

  await user.type(screen.getByLabelText('Search'), 'head{Enter}')
  await screen.findByRole('option', { name: 'Audio' })
  await user.selectOptions(screen.getByLabelText('Category'), 'Audio')
  await user.selectOptions(screen.getByLabelText('Sort by'), 'Price: low to high')

  await expect.poll(() => query).toEqual({ search: 'head', categoryId: 'cat1', sort: 'price,asc' })
})

test('a product without stock is marked', async () => {
  server.use(http.get(url('/products'), () => HttpResponse.json(pageOf({ ...headphones, inStock: false }))))
  openApp('/')
  expect(await screen.findByText('Out of stock')).toBeVisible()
})

test('the next page can be opened', async () => {
  server.use(
    http.get(url('/products'), ({ request }) => {
      const number = Number(new URL(request.url).searchParams.get('page'))
      const product = { ...headphones, name: `Product on page ${number}` }
      return HttpResponse.json({ content: [product], page: { size: 1, number, totalElements: 2, totalPages: 2 } })
    }),
  )
  const user = openApp('/')
  await user.click(await screen.findByRole('button', { name: 'Next' }))

  expect(await screen.findByText('Product on page 1')).toBeVisible()
  expect(screen.getByText('Page 2 of 2')).toBeVisible()
})

test('a product is opened and added to the cart', async () => {
  server.use(
    http.post(url('/cart/items'), async ({ request }) => {
      const { productId, quantity } = await request.json()
      expect(productId).toBe('p1')
      return HttpResponse.json(cartWith(quantity))
    }),
  )
  const user = openAppAs(customer, '/')

  await user.click(await screen.findByRole('link', { name: /Headphones/ }))
  const quantity = await screen.findByLabelText('Quantity')
  await user.clear(quantity)
  await user.type(quantity, '2')
  await user.click(screen.getByRole('button', { name: 'Add to cart' }))

  expect(await screen.findByRole('status')).toHaveTextContent('Added to your cart')
  expect(screen.getByRole('link', { name: 'Cart (2)' })).toBeVisible()
})

test('visitors are asked to log in before buying', async () => {
  openApp('/products/p1')
  expect(await screen.findByRole('button', { name: 'Log in to buy' })).toBeVisible()
})

test('a product without stock cannot be bought', async () => {
  server.use(
    http.get(url('/products/p1/availability'), () => HttpResponse.json({ productId: 'p1', quantity: 0, inStock: false })),
  )
  openAppAs(customer, '/products/p1')

  expect(await screen.findByText('Out of stock')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Add to cart' })).not.toBeInTheDocument()
})

test('an unknown product shows the message of the backend', async () => {
  server.use(http.get(url('/products/p9'), () => apiError(404, 'Product p9 was not found')))
  openApp('/products/p9')
  expect(await screen.findByRole('alert')).toHaveTextContent('Product p9 was not found')
})
