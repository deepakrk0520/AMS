// Breaks one part after the other while people are shopping, and checks what customers notice and
// whether any order, payment or piece of stock gets lost (P15-T04).
//
//   node --test tests/resilience/resilience.test.mjs

import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { after, before, test } from 'node:test'
import { setTimeout as sleep } from 'node:timers/promises'
import { STOCK, amsSql, compose, env, eventually, shopSql, simulator, start, stop } from '../support/environment.mjs'

let admin, products, shopper

const buy = () => simulator.buy(shopper, products, 'tok_visa')
const buysAgain = (seconds) => eventually('a purchase works again', async () => (await buy()).status === 201, seconds)

/** Shoppers buy while something breaks. Returns the status of every checkout. 0 means: no answer. */
async function shopWhile(action) {
  const statuses = []
  let shopping = true
  const shoppers = await Promise.all(Array.from({ length: 5 }, simulator.newShopper))
  const crowd = shoppers.map(async (one) => {
    while (shopping) statuses.push(await simulator.buyAndThinkAgain(one, products, 'tok_visa').then((order) => order.status, () => 0))
  })
  try {
    await action()
  } finally {
    shopping = false
    await Promise.all(crowd)
  }
  return statuses
}

const EVENT_SCHEMAS = ['catalog', 'inventory', 'cart', 'orders', 'payment']

/**
 * Every number has to be 0, whatever has happened before. Only this test may look into all schemas at once: no service
 * can, so nothing but the saga and the events keeps the data of the services in agreement.
 */
function countMistakes() {
  return JSON.parse(shopSql(`SELECT json_build_object(
    'paid orders without a payment', (SELECT count(*) FROM orders.orders o WHERE status = 'PAID'
      AND NOT EXISTS (SELECT 1 FROM payment.payments p WHERE p.order_id = o.id AND p.status = 'CAPTURED' AND p.amount = o.total)),
    'payments without a paid order', (SELECT count(*) FROM payment.payments p WHERE p.status NOT IN ('REFUNDED', 'CANCELLED')
      AND NOT EXISTS (SELECT 1 FROM orders.orders o WHERE o.id = p.order_id AND o.status = 'PAID')),
    'orders that hang', (SELECT count(*) FROM orders.orders WHERE status = 'PENDING'),
    'checkouts that hang', (SELECT count(*) FROM orders.checkouts),
    'events that were not sent', (SELECT count(*) FROM
      (${EVENT_SCHEMAS.map((schema) => `SELECT published_at FROM ${schema}.outbox_messages`).join(' UNION ALL ')}) events
      WHERE published_at IS NULL),
    'products with wrong stock', (SELECT count(*) FROM inventory.inventory i WHERE i.quantity <> ${STOCK} - coalesce((
      SELECT sum(oi.quantity) FROM orders.order_items oi JOIN orders.orders o ON o.id = oi.order_id
      WHERE oi.product_id = i.product_id AND o.status IN ('PENDING', 'PAID')), 0)))`))
}

/** Events that could not be handled end here, and need a person. */
const failedEvents = () => compose('exec', '-T', 'rabbitmq', 'rabbitmqctl', '-q', 'list_queues', 'name', 'messages')
  .split('\n').filter((line) => /failed\s+[1-9]/.test(line))

const nothingIsLost = (seconds) => eventually('nothing is lost', async () => {
  const mistakes = Object.entries(countMistakes()).filter(([, count]) => count !== 0)
  if (mistakes.length > 0) console.log('waiting:', Object.fromEntries(mistakes))
  return mistakes.length === 0
}, seconds)

/** Breaks one service while people buy, and repairs it. */
const without = (service) => shopWhile(async () => {
  await eventually('some orders', async () => Number(shopSql('SELECT count(*) FROM orders.orders')) > 20)
  compose('kill', '--signal', 'SIGKILL', service) // no time to clean up
  await sleep(5000)
  compose('start', service)
  await buysAgain(180)
})

before(async () => {
  ({ admin, products, shopper } = await start('web', 'redis', 'rabbitmq', 'ams-worker', 'fake-integrations'))
}, { timeout: 900_000 })

after(stop)

test('without Redis, the shop is slower but works', async () => {
  const statuses = await shopWhile(async () => {
    compose('stop', 'redis')
    await buysAgain(30)
    compose('start', 'redis')
  })
  assert.deepEqual(statuses.filter((status) => status !== 201), [])
})

test('without RabbitMQ, orders work and refunds wait', async () => {
  compose('stop', 'rabbitmq')
  const order = await buy()
  assert.equal(order.status, 201)
  await simulator.call('POST', `/orders/${order.data.id}/cancel`, { session: shopper.session })
  // payment-service cannot hear about it yet.
  assert.equal(shopSql(`SELECT status FROM payment.payments WHERE order_id = '${order.data.id}'`), 'CAPTURED')
  compose('start', 'rabbitmq')
  await nothingIsLost(120)
})

for (const service of ['order-service', 'payment-service', 'inventory-service']) {
  test(`after a crash of ${service} in the middle of purchases, nothing is lost`, { timeout: 720_000 }, async () => {
    const statuses = await without(service)
    assert.ok(statuses.includes(201))
    assert.ok(statuses.some((status) => status !== 201), 'the crash was not noticed, so this test proves nothing')
    // CheckoutRecovery finishes or undoes checkouts that hang for more than a few minutes.
    await nothingIsLost(480)
  })
}

test('without the cart, people can still look at products and at their orders', async () => {
  compose('stop', 'cart-service')
  const status = async (path) => (await simulator.call('GET', path, { session: shopper.session })).status
  assert.equal(await status('/cart'), 503)
  assert.equal(await status('/products'), 200)
  assert.equal(await status('/orders'), 200)
  compose('start', 'cart-service')
  await buysAgain(120)
})

test('without Keycloak, people who are signed in can go on shopping', async () => {
  const signedIn = await simulator.newShopper()
  await simulator.buy(signedIn, products, 'tok_visa') // the services have their own token now, too
  compose('stop', 'keycloak')
  assert.equal((await simulator.buy(signedIn, products, 'tok_visa')).status, 201)
  await assert.rejects(simulator.newShopper())
  compose('up', '-d', '--no-deps', '--wait', 'keycloak')
  await simulator.newShopper()
})

test('without the configuration and the discovery, running services continue', async () => {
  compose('stop', 'config-service', 'discovery-service')
  await sleep(20_000) // longer than an entry in the registry lives
  const order = await buy()
  compose('start', 'config-service', 'discovery-service')
  assert.equal(order.status, 201)
})

test('a second instance takes over while the first one is away', { timeout: 300_000 }, async () => {
  compose('up', '-d', '--no-deps', '--wait', '--scale', 'catalog-service=2', 'catalog-service')
  await sleep(15_000) // until the gateway and order-service know both
  const [first] = compose('ps', '-q', 'catalog-service').trim().split('\n')
  execFileSync('docker', ['stop', first])
  const statuses = await shopWhile(() => sleep(5000))
  assert.deepEqual(statuses.filter((status) => status !== 201), [])
  compose('up', '-d', '--no-deps', '--wait', '--scale', 'catalog-service=1', 'catalog-service')
  await buysAgain(60)
})

test('when PostgreSQL is away, the shop answers quickly, and recovers without a restart', { timeout: 300_000 }, async () => {
  compose('stop', 'postgres')
  const began = Date.now()
  const { status } = await simulator.call('GET', '/orders', { session: shopper.session })
  assert.ok(status >= 500, `status ${status}`)
  assert.ok(Date.now() - began < 35_000)
  compose('start', 'postgres')
  await buysAgain(60)
  await nothingIsLost(420)
})

test('when the payment provider is slow and fails, nobody pays twice', { timeout: 600_000 }, async () => {
  const statuses = await shopWhile(async () => {
    await simulator.call('PUT', '/admin/faults/payment-service/PAYMENT_OUTAGE?seconds=20', { session: admin })
    await sleep(25_000)
  })
  assert.ok(statuses.includes(503))
  await buysAgain(60)
  await nothingIsLost(420)
})

test('no event had to be given up', () => {
  assert.deepEqual(failedEvents(), [])
})

test('a backup of the shop can be restored', () => {
  const inPostgres = (command) => compose('exec', '-T', 'postgres', 'sh', '-c', command)
  inPostgres('createdb -U shopsphere restored')
  inPostgres('pg_dump -U shopsphere --format=custom shopsphere | pg_restore -U shopsphere --exit-on-error -d restored')
  const count = 'SELECT (SELECT count(*) FROM orders.orders), (SELECT count(*) FROM payment.payments), (SELECT sum(quantity) FROM inventory.inventory)'
  assert.equal(inPostgres(`psql -U shopsphere -Atc "${count}" restored`), inPostgres(`psql -U shopsphere -Atc "${count}" shopsphere`))
})

test('AMS catches up after its worker and its Redis were away', { timeout: 300_000 }, async () => {
  compose('kill', 'ams-worker')
  const event = (status) => fetch(`http://localhost:${env.AMS_API_PORT}/api/v1/monitoring/events`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.AMS_MONITORING_TOKEN}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ key: 'disk', status, service: 'warehouse', title: 'Disk full', severity: 'critical' }),
  })
  assert.equal((await event('firing')).status, 204)
  compose('restart', 'ams-redis')
  compose('start', 'ams-worker')
  await eventually('the incident is in ServiceNow, although nobody was there to send it',
    async () => Number(amsSql("SELECT count(*) FROM deliveries WHERE channel ILIKE 'servicenow' AND status = 'DELIVERED'")) >= 1, 120)
})
