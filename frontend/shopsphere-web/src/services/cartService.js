import api, { body } from './api.js'

// Every call resolves to the updated cart: { items, total }.

export const getCart = () => api.get('/cart').then(body)

export const addItem = (productId, quantity) => api.post('/cart/items', { productId, quantity }).then(body)

export const setItemQuantity = (productId, quantity) =>
  api.put(`/cart/items/${productId}`, { quantity }).then(body)

export const removeItem = (productId) => api.delete(`/cart/items/${productId}`).then(body)
