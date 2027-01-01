import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { User } from 'oidc-client-ts'
import { MemoryRouter } from 'react-router-dom'
import App from '../App.jsx'
import { userManager } from '../services/session.js'

/** Opens the whole app at a path. Returns a "user" that can click and type. */
export function openApp(path) {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
  return userEvent.setup()
}

/** The same, but already signed in. What is stored here is what Keycloak gives after a login. */
export function openAppAs(account, path, secondsLeft = 300) {
  userManager.storeUser(new User({
    access_token: 'test-token',
    refresh_token: 'refresh-1',
    token_type: 'Bearer',
    expires_at: Math.floor(Date.now() / 1000) + secondsLeft,
    profile: { sub: account.id, email: account.email, roles: [account.role] },
  }))
  return openApp(path)
}
