import api, { body, pageParams } from './api.js'

/** Actions that the AI proposes. filters: { status, incident_id } */
export const listActions = (filters, page = 1) =>
  api.get('/actions', { params: { ...filters, ...pageParams(page) } }).then(body)

/** decision: { status: 'APPROVED' or 'REJECTED', comment } */
export const decide = (id, decision) => api.post(`/actions/${id}/decision`, decision).then(body)
