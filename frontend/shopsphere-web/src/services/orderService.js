import api, { body } from './api.js'

/** Retrying with the same key returns the original order instead of charging twice. */
export const checkout = ({ addressId, paymentToken }, idempotencyKey) =>
  api
    .post('/checkout', { addressId, paymentToken }, { headers: { 'Idempotency-Key': idempotencyKey } })
    .then(body)

export const listOrders = (page) => api.get('/orders', { params: { page } }).then(body)

export const getOrder = (id) => api.get(`/orders/${id}`).then(body)

export const getPayment = (orderId) => api.get(`/orders/${orderId}/payment`).then(body)

export const cancelOrder = (id) => api.post(`/orders/${id}/cancel`).then(body)
