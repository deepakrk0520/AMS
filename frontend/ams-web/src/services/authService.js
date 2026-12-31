import api, { body } from './api.js'

/** Resolves to the token. The API expects form fields here, and calls the email "username" (OAuth2). */
export async function login({ email, password }) {
  const { data } = await api.post('/auth/login', new URLSearchParams({ username: email, password }))
  return data.access_token
}

export const logout = () => api.post('/auth/logout')

export const fetchCurrentUser = () => api.get('/auth/me').then(body)
