import api, { body, pageParams } from './api.js'

export const listNotifications = (page) => api.get('/notifications', { params: pageParams(page) }).then(body)

export const countUnread = () =>
  api.get('/notifications', { params: { unread: true, limit: 1 } }).then((response) => response.data.total)

export const markAllRead = () => api.post('/notifications/read')

/** Needs the role ADMIN. */
export const listAuditLogs = (actor, page) =>
  api.get('/audit-logs', { params: { actor, ...pageParams(page) } }).then(body)
