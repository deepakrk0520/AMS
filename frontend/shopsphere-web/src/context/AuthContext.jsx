import { AuthProvider as OidcProvider, useAuth as useOidc } from 'react-oidc-context'
import { useLocation, useNavigate } from 'react-router-dom'
import { userManager } from '../services/session.js'

/** Knows who is signed in. Every component below it can ask with useAuth(). */
export function AuthProvider({ children }) {
  const navigate = useNavigate()

  // Runs when Keycloak has sent the browser back. "state" is the page that login() has remembered.
  function returnToPage(oidcUser) {
    navigate(oidcUser.state ?? '/', { replace: true })
  }

  return <OidcProvider userManager={userManager} onSigninCallback={returnToPage}>{children}</OidcProvider>
}

export function useAuth() {
  const oidc = useOidc()
  const { pathname, search } = useLocation()
  const person = oidc.user?.profile
  const page = pathname + search

  return {
    user: person ? { id: person.sub, email: person.email } : null,
    loading: oidc.isLoading,
    error: oidc.error,
    isAuthenticated: Boolean(person),
    isAdmin: person?.roles?.includes('ADMIN') ?? false,
    // All three leave our pages. Keycloak sends the browser back afterwards.
    login: () => oidc.signinRedirect({ state: page }),
    signUp: () => oidc.signinRedirect({ state: page, prompt: 'create' }),
    logout: () => oidc.signoutRedirect(),
  }
}
