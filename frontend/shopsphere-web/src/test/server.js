import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'

/** The backend URL of a path, for handlers that a single test adds with server.use(...). */
export const url = (path) => `http://localhost:8080/api/v1${path}`

export const customer = { id: 'c1', firstName: 'Ada', lastName: 'Lovelace', email: 'ada@example.com', role: 'CUSTOMER' }
export const admin = { ...customer, id: 'a1', firstName: 'Root', role: 'ADMIN' }

export const audio = { id: 'cat1', name: 'Audio', description: null }
export const headphones = {
  id: 'p1', sku: 'HP-1', name: 'Headphones', description: 'Over-ear', price: 100, category: audio, active: true, inStock: true,
}
export const address = {
  line1: '1 Main Street', line2: '', city: 'Pune', state: 'MH', postalCode: '411001', country: 'India',
}
export const paidOrder = {
  id: 'o1', customerId: 'c1', status: 'PAID', total: 200, shippingAddress: address, createdAt: '2026-12-31T06:00:00Z',
  items: [{ productId: 'p1', sku: 'HP-1', productName: 'Headphones', unitPrice: 100, quantity: 2 }],
}

/** What the gateway answers for the order page. */
export const detailsOf = (order, payment = { status: 'CAPTURED', reference: 'sim_1' }) => ({ order, payment })

export const emptyCart = { items: [], total: 0 }
export const cartWith = (quantity) => ({
  items: [{
    productId: 'p1', sku: 'HP-1', name: 'Headphones', unitPrice: 100, quantity, lineTotal: 100 * quantity, available: true,
  }],
  total: 100 * quantity,
})

export const pageOf = (...content) => ({
  content, page: { size: 20, number: 0, totalElements: content.length, totalPages: 1 },
})

export const apiError = (status, message) => HttpResponse.json({ status, message }, { status })

/** Plays the backend for the tests: a shop with one product and a customer with an empty cart. */
export const server = setupServer(
  http.get(url('/auth/me'), () => HttpResponse.json(customer)),
  http.get(url('/categories'), () => HttpResponse.json([audio])),
  http.get(url('/products'), () => HttpResponse.json(pageOf(headphones))),
  http.get(url('/products/p1'), () => HttpResponse.json(headphones)),
  http.get(url('/products/p1/availability'), () => HttpResponse.json({ productId: 'p1', quantity: 5, inStock: true })),
  http.get(url('/cart'), () => HttpResponse.json(emptyCart)),
  http.get(url('/customers/me/addresses'), () => HttpResponse.json([{ id: 'ad1', address }])),
  http.get(url('/orders/o1/details'), () => HttpResponse.json(detailsOf(paidOrder))),
)
