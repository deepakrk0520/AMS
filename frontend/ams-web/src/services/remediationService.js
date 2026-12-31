import api, { body, pageParams } from './api.js'

/** The actions that AMS has carried out, newest first. */
export const listRemediations = (page) =>
  api.get('/remediations', { params: pageParams(page) }).then(body)

/** Results of the last 30 days, and the problems that come back. */
export const getReport = () => api.get('/remediations/report').then(body)
