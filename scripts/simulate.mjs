// Produces realistic telemetry for ShopSphere (P4-T07): shoppers and failures.
//
//   node --env-file=.env scripts/simulate.mjs traffic [minutes]
//   node --env-file=.env scripts/simulate.mjs fault <service> <type> [seconds]
//   node --env-file=.env scripts/simulate.mjs stop <service> <type>
//
// Services: customer-, catalog-, inventory-, cart-, order- and payment-service
// Types: ERRORS, LATENCY, SLOW_DATABASE, and PAYMENT_OUTAGE (only payment-service)
// See docs/tickets/P4-T07-failure-simulation.md. Creates its own accounts and products (SIM-...).

import { execFileSync } from 'node:child_process'
import { randomInt, randomUUID } from 'node:crypto'
import { setTimeout as sleep } from 'node:timers/promises'
import { pathToFileURL } from 'node:url'
import { Session } from './login.mjs'

const API = process.env.API_URL ?? 'http://localhost:8080'
const KEYCLOAK = process.env.KEYCLOAK_CONTAINER ?? 'shopsphere-keycloak'
const PASSWORD = process.env.SIMULATOR_PASSWORD
const ADMIN = 'sim-admin@example.com'
const SHOPPERS = 5

const statusCounts = {}

/** Sends one request. Error responses are part of the simulation, so they are counted, not thrown. */
export async function call(method, path, { session, body, headers } = {}) {
  const response = await fetch(`${API}/api/v1${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(session && { Authorization: `Bearer ${await session.token()}` }),
      ...headers,
    },
    body: body && JSON.stringify(body),
  })
  statusCounts[response.status] = (statusCounts[response.status] ?? 0) + 1
  const text = await response.text()
  return {
    ok: response.ok,
    status: response.status,
    requestId: response.headers.get('X-Request-Id'),
    data: text && JSON.parse(text),
  }
}

// --- Setup

/**
 * Signs the simulator's admin in, and creates the account at the first time. Nobody can become an admin through the
 * shop, so that happens with the command line program in the container of Keycloak.
 */
export async function adminSession() {
  try {
    return await new Session().signIn(ADMIN, PASSWORD)
  } catch {
    await new Session().signUp(ADMIN, PASSWORD)
    execFileSync('docker', ['exec', '-e', `EMAIL=${ADMIN}`, KEYCLOAK, 'bash', '-c', `cd /opt/keycloak/bin && export KC_OPTS=-Duser.home=/tmp &&
      ./kcadm.sh config credentials --server http://localhost:8080 --realm master --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD" &&
      ./kcadm.sh add-roles -r shopsphere --uusername "$EMAIL" --rolename ADMIN`], { stdio: 'pipe' })
    return new Session().signIn(ADMIN, PASSWORD)
  }
}

/** Creates a few products on the first run and fills up their stock on every run. */
export async function prepareProducts(session, stock = 1000) {
  let products = await simulatorProducts()
  if (products.length === 0) {
    const category = await call('POST', '/admin/categories', { session, body: { name: 'Simulator' } })
    for (const [i, name] of ['Desk lamp', 'Headphones', 'Backpack', 'Coffee mug'].entries()) {
      await call('POST', '/admin/products', {
        session,
        body: { sku: `SIM-${i + 1}`, name, price: 250 * (i + 1), categoryId: category.data.id },
      })
    }
    products = await simulatorProducts()
  }
  for (const { id } of products) await addStock(session, id, stock)
  return products
}

/** inventory-service hears about a new product a moment later, by event. Until then, it does not know it. */
async function addStock(session, productId, change) {
  const added = await call('POST', `/admin/inventory/${productId}/adjustments`, { session, body: { change } })
  if (added.status === 404) {
    await sleep(500)
    await addStock(session, productId, change)
  }
}

async function simulatorProducts() {
  return (await call('GET', '/products?search=SIM-')).data.content
}

// --- Shoppers

export async function newShopper() {
  const email = `sim-${randomUUID()}@example.com`
  const session = await new Session().signUp(email, PASSWORD)
  const address = await call('POST', '/customers/me/addresses', {
    session,
    body: { line1: '1 Main Street', city: 'Pune', state: 'MH', postalCode: '411001', country: 'India' },
  })
  return { session, addressId: address.data.id }
}

/** Looks around and buys one product. */
export async function buy({ session, addressId }, products, paymentToken = randomPaymentToken()) {
  const product = products[randomInt(products.length)]
  await call('GET', '/products?sort=price,asc')
  await call('GET', `/products/${product.id}`)
  await call('POST', '/cart/items', { session, body: { productId: product.id, quantity: randomInt(1, 4) } })
  return call('POST', '/checkout', {
    session,
    headers: { 'Idempotency-Key': randomUUID() },
    body: { addressId, paymentToken },
  })
}

/** Like buy(), but one customer in ten cancels the order again. */
export async function buyAndThinkAgain(shopper, products, paymentToken) {
  const order = await buy(shopper, products, paymentToken)
  if (order.ok && randomInt(10) === 0) {
    await call('POST', `/orders/${order.data.id}/cancel`, { session: shopper.session })
  }
  return order
}

/** One card in ten is declined. */
function randomPaymentToken() {
  return randomInt(10) === 0 ? 'tok_declined' : 'tok_visa'
}

async function shopUntil(end, products) {
  while (Date.now() < end) {
    const shopper = await newShopper()
    for (let i = 0; i < 10 && Date.now() < end; i++) {
      await buyAndThinkAgain(shopper, products)
      await sleep(randomInt(200, 1500))
    }
  }
}

// --- Commands

const commands = {
  async traffic(minutes = 5) {
    const products = await prepareProducts(await adminSession())
    console.log(`${SHOPPERS} shoppers for ${minutes} minutes. Stop with Ctrl+C.`)
    const end = Date.now() + minutes * 60_000
    await Promise.all(Array.from({ length: SHOPPERS }, () => shopUntil(end, products)))
    console.log('Responses by status:', statusCounts)
  },

  async fault(service, type, seconds = 120) {
    const { status, data } = await call('PUT', `/admin/faults/${service}/${type}?seconds=${seconds}`, { session: await adminSession() })
    console.log(status, data)
  },

  async stop(service, type) {
    const { status, data } = await call('DELETE', `/admin/faults/${service}/${type}`, { session: await adminSession() })
    console.log(status, data)
  },
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [name, ...args] = process.argv.slice(2)
  if (!commands[name] || !PASSWORD) {
    console.error('Usage: node --env-file=.env scripts/simulate.mjs traffic|fault|stop ...  (SIMULATOR_PASSWORD must be set)')
    process.exit(1)
  }
  await commands[name](...args)
}
