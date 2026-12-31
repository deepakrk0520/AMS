import api, { body } from './api.js'

export const getProfile = () => api.get('/customers/me').then(body)

export const updateProfile = (profile) => api.put('/customers/me', profile).then(body)

/** Resolves to [{ id, address }]. */
export const listAddresses = () => api.get('/customers/me/addresses').then(body)

export const addAddress = (address) => api.post('/customers/me/addresses', address).then(body)

export const deleteAddress = (id) => api.delete(`/customers/me/addresses/${id}`)
