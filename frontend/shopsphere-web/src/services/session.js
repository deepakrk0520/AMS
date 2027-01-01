import { UserManager } from 'oidc-client-ts'

const shop = window.location.origin

/**
 * Does the login with OpenID Connect: it sends the browser to the login page of Keycloak, and exchanges the code that
 * comes back for tokens (with PKCE). Our pages never see a password.
 *
 * It keeps the tokens in sessionStorage: they survive a refresh of the page and are gone when the tab closes. Any
 * script on the page can read them, so never use dangerouslySetInnerHTML or scripts from strangers.
 */
export const userManager = new UserManager({
  authority: `${shop}/realms/shopsphere`,
  client_id: 'shopsphere-web',
  redirect_uri: `${shop}/signed-in`,
  post_logout_redirect_uri: `${shop}/`,
  scope: 'openid',
  automaticSilentRenew: false, // getToken() does it
})

let renewal = null

/** The token for a request, or null if nobody is signed in. A token lasts only five minutes, then this gets a new one. */
export async function getToken() {
  const user = await userManager.getUser()
  if (!user) return null
  if (user.expires_in > 30) return user.access_token

  // Requests at the same moment share one renewal. Keycloak thinks a refresh token was stolen if it comes twice.
  renewal ??= userManager.signinSilent().finally(() => { renewal = null })
  try {
    return (await renewal).access_token
  } catch {
    await forgetUser() // the session is over
    return null
  }
}

export const forgetUser = () => userManager.removeUser()
