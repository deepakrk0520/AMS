import api, { body } from './api.js'

// "Services" are the systems that AMS watches, such as shopsphere-api.

/** All of them. 100 is the most the API returns at once. */
export const listServices = (status) => api.get('/services', { params: { status, limit: 100 } }).then(body)

export const getService = (id) => api.get(`/services/${id}`).then(body)

/** Updates the service with this id, or creates a new one if there is no id yet. */
export function saveService(id, service) {
  if (id) return api.put(`/services/${id}`, service).then(body)
  return api.post('/services', service).then(body)
}

export const deleteService = (id) => api.delete(`/services/${id}`)

export const listHealthChecks = (id) => api.get(`/services/${id}/health-checks`).then(body)

export const checkNow = (id) => api.post(`/services/${id}/health-checks`).then(body)
