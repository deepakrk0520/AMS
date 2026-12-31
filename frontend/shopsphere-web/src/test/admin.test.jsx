import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { openAppAs } from './renderApp.jsx'
import { admin, apiError, headphones, pageOf, server, url } from './server.js'

test('an admin creates a product', async () => {
  const products = []
  server.use(
    http.get(url('/admin/products'), () => HttpResponse.json(pageOf(...products))),
    http.post(url('/admin/products'), async ({ request }) => {
      const product = await request.json()
      expect(product).toEqual({ sku: 'HP-1', name: 'Headphones', price: '100', categoryId: 'cat1', description: '' })
      products.push(headphones)
      return HttpResponse.json(headphones, { status: 201 })
    }),
  )
  const user = openAppAs(admin, '/admin/products')

  await user.click(await screen.findByRole('button', { name: 'New product' }))
  await user.type(await screen.findByLabelText('SKU'), 'HP-1')
  await user.type(screen.getByLabelText('Name'), 'Headphones')
  await user.type(screen.getByLabelText('Price'), '100')
  await user.selectOptions(screen.getByLabelText('Category'), 'Audio')
  await user.click(screen.getByRole('button', { name: 'Save product' }))

  expect(await screen.findByRole('cell', { name: 'Headphones' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Save product' })).not.toBeInTheDocument()
})

test('an admin edits and hides a product', async () => {
  let product = headphones
  server.use(
    http.get(url('/admin/products'), () => HttpResponse.json(pageOf(product))),
    http.put(url('/admin/products/p1'), async ({ request }) => {
      product = { ...product, ...(await request.json()) }
      return HttpResponse.json(product)
    }),
    http.patch(url('/admin/products/p1/status'), async ({ request }) => {
      product = { ...product, ...(await request.json()) }
      return HttpResponse.json(product)
    }),
  )
  const user = openAppAs(admin, '/admin/products')

  await user.click(await screen.findByRole('button', { name: 'Edit Headphones' }))
  const name = await screen.findByLabelText('Name')
  expect(screen.getByLabelText('Category')).toHaveValue('cat1')
  await user.clear(name)
  await user.type(name, 'Earbuds')
  await user.click(screen.getByRole('button', { name: 'Save product' }))
  await user.click(await screen.findByRole('button', { name: 'Hide Earbuds' }))

  expect(await screen.findByRole('cell', { name: 'Hidden' })).toBeVisible()
})

test('an admin receives stock, and an impossible change shows the reason', async () => {
  let quantity = 1
  server.use(
    http.get(url('/admin/inventory'), () =>
      HttpResponse.json(pageOf({
        productId: 'p1', sku: 'HP-1', productName: 'Headphones', quantity, reorderLevel: 2, lowStock: quantity <= 2,
      }))),
    http.post(url('/admin/inventory/p1/adjustments'), async ({ request }) => {
      const { change } = await request.json()
      if (quantity + change < 0) return apiError(409, `Only ${quantity} of Headphones in stock`)
      quantity += change
      return HttpResponse.json({})
    }),
  )
  const user = openAppAs(admin, '/admin/inventory')

  expect(await screen.findByText('Low')).toBeVisible()
  await user.type(screen.getByLabelText('Stock change for Headphones'), '9')
  await user.click(screen.getByRole('button', { name: 'Apply' }))
  expect(await screen.findByRole('cell', { name: '10' })).toBeVisible()

  await user.type(screen.getByLabelText('Stock change for Headphones'), '-11')
  await user.click(screen.getByRole('button', { name: 'Apply' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Only 10 of Headphones in stock')
})

test('a category in use cannot be deleted', async () => {
  server.use(
    http.delete(url('/admin/categories/cat1'), () => apiError(409, 'Category Audio still has products')),
  )
  const user = openAppAs(admin, '/admin/categories')

  await user.click(await screen.findByRole('button', { name: 'Delete Audio' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Category Audio still has products')
})
