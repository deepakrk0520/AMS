import axios from 'axios'
import { forgetUser, getToken } from './session.js'

const baseURL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8080').replace(/\/+$/, '')

// All backend routes are versioned (ADR-004).
const config = {
  baseURL: `${baseURL}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
}

// Sends the signed-in user's token.
const api = axios.create(config)

// For the public catalogue. It sends no token, so an expired session cannot block browsing.
export const publicApi = axios.create(config)

api.interceptors.request.use(async (config) => {
  const token = await getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    // The backend does not accept the token. ProtectedRoute then asks for a new login.
    if (error.response?.status === 401) await forgetUser()
    return Promise.reject(error)
  },
)

/** Unwraps the JSON body: api.get(...).then(body). */
export const body = (response) => response.data

/** Turns any Axios error into a short, user-safe message. */
export function errorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error.response) {
    return 'Cannot reach the server. Check your connection and try again.'
  }
  const { status, data } = error.response
  if (status === 403) return 'You do not have permission to do that.'
  if (status === 503 && data?.message) return data.message // the payment provider is down
  if (status >= 500) return 'The server had a problem. Please try again later.'
  return data?.message || fallback
}

export default api
