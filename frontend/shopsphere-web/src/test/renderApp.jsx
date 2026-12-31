import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router-dom'
import App from '../App.jsx'
import { saveToken } from '../services/tokenStorage.js'
import { server, url } from './server.js'

/** Opens the whole app at a path. Returns a "user" that can click and type. */
export function openApp(path) {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
  return userEvent.setup()
}

/** The same, but already signed in. */
export function openAppAs(account, path) {
  saveToken('test-token')
  server.use(http.get(url('/auth/me'), () => HttpResponse.json(account)))
  return openApp(path)
}
