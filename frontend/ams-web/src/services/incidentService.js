import api, { body, pageParams } from './api.js'

/** filters: { status, severity, service_id }. Empty ones are left out. */
export const listIncidents = (filters, page = 1) =>
  api.get('/incidents', { params: { ...filters, ...pageParams(page) } }).then(body)

/** With its alerts and analyses. */
export const getIncident = (id) => api.get(`/incidents/${id}`).then(body)

export const getTimeline = (id) => api.get(`/incidents/${id}/timeline`).then(body)

/** Suspects and patterns that AMS finds without AI. */
export const getRootCause = (id) => api.get(`/incidents/${id}/root-cause`).then(body)

export const createIncident = (incident) => api.post('/incidents', incident).then(body)

/** Send only the fields that change. */
export const updateIncident = (id, changes) => api.patch(`/incidents/${id}`, changes).then(body)

export const changeStatus = (id, status) => api.post(`/incidents/${id}/status`, { status }).then(body)

export const addComment = (id, text) => api.post(`/incidents/${id}/comments`, { text })
