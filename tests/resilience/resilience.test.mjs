// Breaks one part after the other while people are shopping, and checks what customers notice and
// whether any order, payment or piece of stock gets lost (P15-T04).
//
//   node --test tests/resilience/resilience.test.mjs

import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { amsSql, compose, env, eventually, shopSql, simulator, start, stop } from '../support/environment.mjs'

let admin, products, shopper

const buy = () => simulator.buy(shopper, products, 'tok_visa')
const buysAgain = (seconds) => eventually('a purchase works again', async () => (await buy()).status === 201, seconds)

/** Shoppers buy while something breaks. Returns the status of every checkout. 0 means: no answer. */
async function shopWhile(action) {
  const statuses = []
  let shopping = true
  const shoppers = await Promise.all(Array.from({ length: 5 }, simulator.newShopper))
  const crowd = shoppers.map(async (one) => {
    while (shopping) statuses.push(await simulator.buy(one, products, 'tok_visa').then((order) => order.status, () => 0))
  })
  try {
    await action()
  } finally {
    shopping = false
    await Promise.all(crowd)
  }
  return statuses
}

/** Every number has to be 0, whatever has happened before. */
function countMistakes() {
  return JSON.parse(shopSql(`SELECT json_build_object(
    'paid orders without a payment', (SELECT count(*) FROM orders o WHERE status = 'PAID'
      AND NOT EXISTS (SELECT 1 FROM payments p WHERE p.order_id = o.id AND p.status = 'CAPTURED')),
    'cancelled orders without a refund', (SELECT count(*) FROM orders o JOIN payments p ON p.order_id = o.id
      WHERE o.status IN ('CANCELLED', 'PAYMENT_FAILED') AND p.status <> 'REFUNDED'),
    'orders that hang', (SELECT count(*) FROM orders WHERE status = 'PENDING'),
    'events that were not sent', (SELECT count(*) FROM outbox_messages WHERE published_at IS NULL),
    'products with wrong stock', (SELECT count(*) FROM inventory i WHERE i.quantity <> 1000 - coalesce((
      SELECT sum(oi.quantity) FROM order_items oi JOIN orders o ON o.id = oi.order_id
      WHERE oi.product_id = i.product_id AND o.status IN ('PENDING', 'PAID')), 0)))`))
}

const nothingIsLost = (seconds) => eventually('nothing is lost', async () => {
  const mistakes = Object.entries(countMistakes()).filter(([, count]) => count !== 0)
  if (mistakes.length > 0) console.log('waiting:', Object.fromEntries(mistakes))
  return mistakes.length === 0
}, seconds)

before(async () => {
  ({ admin, products, shopper } = await start('web', 'rabbitmq', 'ams-worker', 'fake-integrations'))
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
  await simulator.call('POST', `/orders/${order.data.id}/cancel`, { token: shopper.token })
  assert.equal(shopSql(`SELECT status FROM payments WHERE order_id = '${order.data.id}'`), 'REFUND_PENDING')
  compose('start', 'rabbitmq')
  await nothingIsLost(120)
})

test('after a crash of the API in the middle of purchases, nothing is lost', { timeout: 600_000 }, async () => {
  const statuses = await shopWhile(async () => {
    await eventually('some orders', async () => Number(shopSql('SELECT count(*) FROM orders')) > 20)
    compose('kill', '--signal', 'SIGKILL', 'api') // no time to clean up
    compose('start', 'api')
    await buysAgain(120)
  })
  assert.ok(statuses.includes(201))
  assert.ok(statuses.some((status) => status !== 201), 'the crash was not noticed, so this test proves nothing')
  // CheckoutRecovery cleans up orders that hang for more than a few minutes.
  await nothingIsLost(420)
})

test('when PostgreSQL is away, the API answers quickly, and recovers without a restart', { timeout: 300_000 }, async () => {
  compose('stop', 'postgres')
  const began = Date.now()
  const { status } = await simulator.call('GET', '/orders', { token: shopper.token })
  assert.ok(status >= 500, `status ${status}`)
  assert.ok(Date.now() - began < 35_000)
  compose('start', 'postgres')
  await buysAgain(60)
  await nothingIsLost(420)
})

test('when the payment provider is slow and fails, nobody pays twice', { timeout: 600_000 }, async () => {
  const statuses = await shopWhile(async () => {
    await simulator.call('PUT', '/admin/faults/PAYMENT_OUTAGE?seconds=20', { token: admin })
    await new Promise((done) => setTimeout(done, 25_000))
  })
  assert.ok(statuses.includes(503))
  await buysAgain(60)
  assert.equal(shopSql('SELECT count(*) FROM (SELECT order_id FROM payments GROUP BY order_id HAVING count(*) > 1) twice'), '0')
  await nothingIsLost(420)
})

test('a backup of the shop can be restored', () => {
  const inPostgres = (command) => compose('exec', '-T', 'postgres', 'sh', '-c', command)
  inPostgres('createdb -U shopsphere restored')
  inPostgres('pg_dump -U shopsphere --format=custom shopsphere | pg_restore -U shopsphere --exit-on-error -d restored')
  const count = 'SELECT (SELECT count(*) FROM orders), (SELECT count(*) FROM payments), (SELECT sum(quantity) FROM inventory)'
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
