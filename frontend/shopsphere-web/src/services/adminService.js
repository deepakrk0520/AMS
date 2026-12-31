import api, { body } from './api.js'

// Needs the ADMIN role; the backend enforces it.

export const listProducts = (page) => api.get('/admin/products', { params: { page } }).then(body)

/** Updates the product with this id, or creates a new one if there is no id yet. */
export function saveProduct(id, product) {
  if (id) return api.put(`/admin/products/${id}`, product).then(body)
  return api.post('/admin/products', product).then(body)
}

export const setProductActive = (id, active) =>
  api.patch(`/admin/products/${id}/status`, { active }).then(body)

export const createCategory = (category) => api.post('/admin/categories', category).then(body)

export const deleteCategory = (id) => api.delete(`/admin/categories/${id}`)

export const listInventory = (lowStock, page) =>
  api.get('/admin/inventory', { params: { lowStock, page } }).then(body)

/** A positive change receives stock, a negative one writes it off. */
export const adjustStock = (productId, change) =>
  api.post(`/admin/inventory/${productId}/adjustments`, { change }).then(body)

export const setReorderLevel = (productId, reorderLevel) =>
  api.put(`/admin/inventory/${productId}/reorder-level`, { reorderLevel }).then(body)
