import api, { body, pageParams } from './api.js'

// Everything here needs the role ADMIN.

export const listIntegrations = () => api.get('/integrations').then(body)

export const listDeliveries = (status, page) =>
  api.get('/integrations/deliveries', { params: { status, ...pageParams(page) } }).then(body)

export const retryDelivery = (id) => api.post(`/integrations/deliveries/${id}/retry`)
