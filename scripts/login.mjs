// Signs people in the way a browser does (OpenID Connect, Authorization Code with PKCE), only without a window:
// it opens the login page of Keycloak, fills in the form, and exchanges the code for tokens.
// Used by the simulator and the tests, so they need no back door.

import { createHash, randomBytes } from 'node:crypto'

// Not through the web shop, because nginx allows only a few logins per minute from one address.
const KEYCLOAK = process.env.KEYCLOAK_URL ?? 'http://localhost:8180'
const SHOP = process.env.SHOP_URL ?? 'http://localhost:8088'
const OIDC = `${KEYCLOAK}/realms/shopsphere/protocol/openid-connect`

const CLIENT = { client_id: 'shopsphere-web', redirect_uri: `${SHOP}/signed-in` }

/** One person in one browser. */
export class Session {
  #cookies = {}
  #tokens
  #expiresAt

  /** Creates an account. Keycloak signs the new person in at once. */
  async signUp(email, password) {
    await this.#start('registrations', { email, password, 'password-confirm': password, firstName: 'Sim', lastName: 'User' })
    return this
  }

  async signIn(email, password) {
    await this.#start('auth', { username: email, password })
    return this
  }

  /** The access token. Gets a new one with the refresh token when less than a minute is left, like the web shop. */
  async token() {
    if (Date.now() > this.#expiresAt - 60_000) {
      await this.#fetchTokens({ grant_type: 'refresh_token', refresh_token: this.#tokens.refresh_token })
    }
    return this.#tokens.access_token
  }

  async #start(page, form) {
    const verifier = randomBytes(32).toString('base64url')
    const challenge = createHash('sha256').update(verifier).digest('base64url')
    const query = new URLSearchParams({
      ...CLIENT, response_type: 'code', scope: 'openid', code_challenge: challenge, code_challenge_method: 'S256',
    })
    const html = await (await this.#browse(`${OIDC}/${page}?${query}`)).text()
    const action = html.match(/<form[^>]*action="([^"]+)"/)[1].replaceAll('&amp;', '&')
    const { pathname, search } = new URL(action)
    const answer = await this.#browse(KEYCLOAK + pathname + search, { method: 'POST', body: new URLSearchParams(form) })
    const location = answer.headers.get('location')
    if (!location) throw new Error(`Keycloak refused ${form.email ?? form.username}`)
    await this.#fetchTokens({ grant_type: 'authorization_code', code: new URL(location).searchParams.get('code'), code_verifier: verifier })
  }

  async #fetchTokens(grant) {
    const response = await fetch(`${OIDC}/token`, { method: 'POST', body: new URLSearchParams({ ...CLIENT, ...grant }) })
    const tokens = await response.json()
    if (!response.ok) throw new Error(`No tokens: ${tokens.error_description}`)
    this.#tokens = tokens
    this.#expiresAt = Date.now() + tokens.expires_in * 1000
  }

  /** fetch() with cookies. Redirects are not followed, because the last one leads to the web shop. */
  async #browse(url, options) {
    const cookie = Object.entries(this.#cookies).map(([name, value]) => `${name}=${value}`).join('; ')
    const response = await fetch(url, { ...options, headers: { cookie }, redirect: 'manual' })
    for (const line of response.headers.getSetCookie()) {
      const [name, ...value] = line.split(';')[0].split('=')
      this.#cookies[name] = value.join('=')
    }
    return response
  }
}
