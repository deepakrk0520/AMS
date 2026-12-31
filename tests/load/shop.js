// Shoppers for k6 (P15-T03). Run it with run.mjs, which also starts the shop.
//
// The numbers of requests are fixed ("arrival rate"). So a slow shop does not get fewer requests, as in real life.

import http from 'k6/http'
import { check } from 'k6'

const API = `${__ENV.API_URL}/api/v1`
const PEAK = Number(__ENV.PEAK || 100)
const SHOPPERS = 90 // one for each virtual user that exists at the start
const WORDS = ['lamp', 'chair', 'mug 12', 'bottle', 'keyboard 99', 'nothing like this']

const phases = (peak) => [
  { duration: '20s', target: peak }, // rising
  { duration: '60s', target: peak }, // steady
]

export const options = {
  scenarios: {
    browse: { executor: 'ramping-arrival-rate', exec: 'browse', startRate: 1, preAllocatedVUs: 50, maxVUs: 400, stages: phases(PEAK) },
    buy: { executor: 'ramping-arrival-rate', exec: 'buy', startRate: 1, preAllocatedVUs: 40, stages: phases(PEAK / 10) },
  },
  // The goals. k6 fails if one is missed.
  thresholds: {
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.99'],
    dropped_iterations: ['count<10'],
    'http_req_duration{name:list}': ['p(95)<300'],
    'http_req_duration{name:search}': ['p(95)<300'],
    'http_req_duration{name:product}': ['p(95)<200'],
    'http_req_duration{name:orders}': ['p(95)<300'],
    'http_req_duration{name:checkout}': ['p(95)<800'],
  },
}

const pick = (list) => list[Math.floor(Math.random() * list.length)]

function send(name, method, path, body, token, headers = {}) {
  const response = http.request(method, API + path, body && JSON.stringify(body), {
    tags: { name },
    headers: { 'Content-Type': 'application/json', ...(token && { Authorization: `Bearer ${token}` }), ...headers },
  })
  const success = check(response, { success: (r) => r.status >= 200 && r.status < 300 })
  if (!success) console.warn(name, response.status, response.error || response.body)
  return response.json()
}

/** Creates the shoppers before the measurement. */
export function setup() {
  const products = send('setup', 'GET', '/products?size=100').content.map((product) => product.id)
  const shoppers = Array.from({ length: SHOPPERS }, () => {
    const email = `load-${crypto.randomUUID()}@example.com`
    const password = crypto.randomUUID()
    send('setup', 'POST', '/auth/register', { firstName: 'Load', lastName: 'Test', email, password })
    const token = send('setup', 'POST', '/auth/login', { email, password }).accessToken
    const address = { line1: '1 Main Street', city: 'Pune', state: 'MH', postalCode: '411001', country: 'India' }
    return { token, addressId: send('setup', 'POST', '/customers/me/addresses', address, token).id }
  })
  return { products, shoppers }
}

export function browse({ products, shoppers }) {
  const page = Math.floor(Math.random() * 20)
  const kind = Math.random()
  if (kind < 0.35) send('list', 'GET', `/products?page=${page}&sort=price,asc`)
  else if (kind < 0.6) send('search', 'GET', `/products?search=${encodeURIComponent(pick(WORDS))}`)
  else if (kind < 0.95) send('product', 'GET', `/products/${pick(products)}`)
  else send('orders', 'GET', '/orders', null, pick(shoppers).token)
}

/** Every shopper has one cart, so no two virtual users share a shopper. */
export function buy({ products, shoppers }) {
  const { token, addressId } = shoppers[__VU % shoppers.length]
  send('cart', 'POST', '/cart/items', { productId: pick(products), quantity: 1 }, token)
  send('checkout', 'POST', '/checkout', { addressId, paymentToken: 'tok_visa' }, token, { 'Idempotency-Key': crypto.randomUUID() })
}
