import axios from 'axios'
import { getToken } from './tokenStorage.js'

// No server name: Vite (development) and nginx (Docker) pass /api on to the AMS API.
const api = axios.create({ baseURL: '/api/v1', timeout: 15000 })

// AuthContext sets this to its logout function.
let onSessionExpired = () => {}

export function setSessionExpiredHandler(handler) {
  onSessionExpired = handler
}

api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // 401 on a request that carried a token means it expired or is invalid.
    // (A 401 from /auth/login is just bad credentials and has no token.)
    if (error.response?.status === 401 && error.config.headers.Authorization) {
      onSessionExpired()
    }
    return Promise.reject(error)
  },
)

/** Unwraps the JSON body: api.get(...).then(body). */
export const body = (response) => response.data

export const PAGE_SIZE = 20

/** The API counts rows, people count pages: page 3 starts after 40 rows. */
export const pageParams = (page) => ({ limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE })

/** Turns any Axios error into a short message for the user. */
export function errorMessage(error) {
  if (!error.response) return 'Cannot reach the server. Check your connection and try again.'
  const { status, data } = error.response
  if (status === 403) return 'You do not have permission to do that.'
  if (status >= 500) return 'The server had a problem. Please try again later.'
  // For wrong input, FastAPI sends a list with one entry per field.
  if (status === 422) return data.detail.map(({ loc, msg }) => `${loc.at(-1)}: ${msg}`).join('. ')
  return data.detail
}

export default api
