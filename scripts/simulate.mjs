// Produces realistic telemetry for ShopSphere (P4-T07): shoppers and failures.
//
//   node --env-file=.env scripts/simulate.mjs traffic [minutes]
//   node --env-file=.env scripts/simulate.mjs fault <service> <type> [seconds]
//   node --env-file=.env scripts/simulate.mjs stop <service> <type>
//
// Services: identity-, catalog-, inventory-, cart-, order- and payment-service
// Types: ERRORS, LATENCY, SLOW_DATABASE, and PAYMENT_OUTAGE (only payment-service)
// See docs/tickets/P4-T07-failure-simulation.md. Creates its own accounts and products (SIM-...).

import { execFileSync } from 'node:child_process'
import { randomInt, randomUUID } from 'node:crypto'
import { setTimeout as sleep } from 'node:timers/promises'
import { pathToFileURL } from 'node:url'

const API = process.env.API_URL ?? 'http://localhost:8080'
const POSTGRES = process.env.POSTGRES_CONTAINER ?? 'shopsphere-postgres'
const PASSWORD = process.env.SIMULATOR_PASSWORD
const ADMIN = 'sim-admin@example.com'
const SHOPPERS = 5

const statusCounts = {}

/** Sends one request. Error responses are part of the simulation, so they are counted, not thrown. */
export async function call(method, path, { token, body, headers } = {}) {
  const response = await fetch(`${API}/api/v1${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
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

async function signIn(email) {
  const { data } = await call('POST', '/auth/login', { body: { email, password: PASSWORD } })
  return data.accessToken
}

async function register(email) {
  await call('POST', '/auth/register', {
    body: { firstName: 'Sim', lastName: 'User', email, password: PASSWORD },
  })
}

// --- Setup

/** Registers the simulator's admin. There is no API for promoting users, so that happens in the database. */
export async function adminToken() {
  await register(ADMIN)
  execFileSync('docker', ['exec', POSTGRES, 'sh', '-c',
    `psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "UPDATE identity.users SET role = 'ADMIN' WHERE email = '${ADMIN}'"`])
  return signIn(ADMIN)
}

/** Creates a few products on the first run and fills up their stock on every run. */
export async function prepareProducts(token, stock = 1000) {
  let products = await simulatorProducts()
  if (products.length === 0) {
    const category = await call('POST', '/admin/categories', { token, body: { name: 'Simulator' } })
    for (const [i, name] of ['Desk lamp', 'Headphones', 'Backpack', 'Coffee mug'].entries()) {
      await call('POST', '/admin/products', {
        token,
        body: { sku: `SIM-${i + 1}`, name, price: 250 * (i + 1), categoryId: category.data.id },
      })
    }
    products = await simulatorProducts()
  }
  for (const { id } of products) await addStock(token, id, stock)
  return products
}

/** inventory-service hears about a new product a moment later, by event. Until then, it does not know it. */
async function addStock(token, productId, change) {
  const added = await call('POST', `/admin/inventory/${productId}/adjustments`, { token, body: { change } })
  if (added.status === 404) {
    await sleep(500)
    await addStock(token, productId, change)
  }
}

async function simulatorProducts() {
  return (await call('GET', '/products?search=SIM-')).data.content
}

// --- Shoppers

export async function newShopper() {
  const email = `sim-${randomUUID()}@example.com`
  await register(email)
  const token = await signIn(email)
  const address = await call('POST', '/customers/me/addresses', {
    token,
    body: { line1: '1 Main Street', city: 'Pune', state: 'MH', postalCode: '411001', country: 'India' },
  })
  return { token, addressId: address.data.id }
}

/** Looks around, buys one product and sometimes cancels the order. */
export async function buy({ token, addressId }, products, paymentToken = randomPaymentToken()) {
  const product = products[randomInt(products.length)]
  await call('GET', '/products?sort=price,asc')
  await call('GET', `/products/${product.id}`)
  await call('POST', '/cart/items', { token, body: { productId: product.id, quantity: randomInt(1, 4) } })
  const order = await call('POST', '/checkout', {
    token,
    headers: { 'Idempotency-Key': randomUUID() },
    body: { addressId, paymentToken },
  })
  if (order.ok && randomInt(10) === 0) {
    await call('POST', `/orders/${order.data.id}/cancel`, { token })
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
      await buy(shopper, products)
      await sleep(randomInt(200, 1500))
    }
  }
}

// --- Commands

const commands = {
  async traffic(minutes = 5) {
    const products = await prepareProducts(await adminToken())
    console.log(`${SHOPPERS} shoppers for ${minutes} minutes. Stop with Ctrl+C.`)
    const end = Date.now() + minutes * 60_000
    await Promise.all(Array.from({ length: SHOPPERS }, () => shopUntil(end, products)))
    console.log('Responses by status:', statusCounts)
  },

  async fault(service, type, seconds = 120) {
    const { status, data } = await call('PUT', `/admin/faults/${service}/${type}?seconds=${seconds}`, { token: await adminToken() })
    console.log(status, data)
  },

  async stop(service, type) {
    const { status, data } = await call('DELETE', `/admin/faults/${service}/${type}`, { token: await adminToken() })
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
