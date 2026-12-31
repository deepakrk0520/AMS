// Starts a separate copy of the whole environment, checks that all parts work together, and
// removes it again (P4-T08). Your normal containers and data are not touched.
//
//   node --test tests/infrastructure/infrastructure.test.mjs

import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHmac } from 'node:crypto'
import { readdirSync, readFileSync } from 'node:fs'
import { after, before, test } from 'node:test'
import {
  PROJECT, ROOT, amsIncidents, amsSql, compose, env, eventually, getJson, isFiring, prometheus, secret, simulator, start, stop,
} from '../support/environment.mjs'

let admin, products, shopper

function grafana(path, body) {
  return getJson(`http://localhost:${env.GRAFANA_PORT}/api${path}`, {
    method: body ? 'POST' : 'GET',
    headers: {
      Authorization: `Basic ${btoa(`${env.GRAFANA_ADMIN_USER}:${env.GRAFANA_ADMIN_PASSWORD}`)}`,
      'Content-Type': 'application/json',
    },
    body: body && JSON.stringify(body),
  })
}

async function runQuery(target, datasource, name) {
  if (datasource.type === 'tempo') {
    await grafana(`/datasources/proxy/uid/tempo/api/search?q=${encodeURIComponent(target.query)}`)
    return
  }
  const expr = target.expr.replaceAll('$__range', '5m')
  const { results } = await grafana('/ds/query', {
    from: 'now-5m', to: 'now',
    queries: [{ ...target, expr, datasource, intervalMs: 15000, maxDataPoints: 100 }],
  })
  assert.equal(results[target.refId].error, undefined, name)
}

before(async () => {
  ({ admin, products, shopper } = await start())
}, { timeout: 900_000 })

after(stop)

test('Prometheus reaches every target', async () => {
  for (const query of ['up{job="shopsphere-api"}', 'up{job="rabbitmq"}', 'pg_up', 'redis_up', 'up{job="ams-api"}', 'up{job="ams-ai"}', 'up{job="ams-mcp"}']) {
    await eventually(`${query} is 1`, async () => (await prometheus(query))[0]?.value[1] === '1')
  }
})

test('the database user of the MCP server can read views and statistics, and nothing else', () => {
  const asMcp = (sql) => compose('exec', '-T', '-e', `PGPASSWORD=${env.AMS_MCP_DB_PASSWORD}`, 'postgres',
    'psql', '-h', 'localhost', '-U', 'ams_mcp', '-d', 'shopsphere', '-Atc', sql)
  asMcp('SELECT count(*) FROM diagnostic_orders')
  assert.throws(() => asMcp('SELECT * FROM users'))
  assert.throws(() => asMcp('SELECT * FROM orders'))
  assert.throws(() => asMcp('SET default_transaction_read_only = off; DELETE FROM diagnostic_events'))
})

test('the MCP server refuses requests without its key', async () => {
  const response = await fetch(`http://localhost:${env.AMS_MCP_PORT}/mcp`, { method: 'POST' })
  assert.equal(response.status, 401)
})

test('the AMS worker checks the health of a service', async () => {
  const sql = "INSERT INTO services (id, name, description, owner, health_url, status) VALUES " +
    "(gen_random_uuid(), 'rabbitmq', '', '', 'http://rabbitmq:15672/', 'UNKNOWN')"
  amsSql(sql)
  await eventually('service is UP',
    async () => amsSql("SELECT status FROM services WHERE name = 'rabbitmq'") === 'UP', 90)
})

test('an incident reaches ServiceNow, the chat and the webhook, and ends in ServiceNow', async () => {
  const other = `http://localhost:${env.FAKE_INTEGRATIONS_PORT}`
  const response = await fetch(`http://localhost:${env.AMS_API_PORT}/api/v1/monitoring/events`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${env.AMS_MONITORING_TOKEN}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ key: 'disk', status: 'firing', service: 'warehouse', title: 'Disk full', severity: 'critical' }),
  })
  assert.equal(response.status, 204)

  const state = await eventually('all three have heard of it', async () => {
    const found = await getJson(`${other}/state`)
    return found.tickets.length === 1 && found.chat.length > 0 && found.webhooks.length > 0 && found
  })
  assert.equal(state.tickets[0].short_description, 'Disk full')
  assert.match(state.chat[0], /^CRITICAL: new incident/)
  const { body, headers } = state.webhooks[0]
  const signature = createHmac('sha256', Buffer.from(env.AMS_WEBHOOK_SECRET.slice('whsec_'.length), 'base64'))
    .update(`${headers['webhook-id']}.${headers['webhook-timestamp']}.${body}`).digest('base64')
  assert.equal(headers['webhook-signature'], `v1,${signature}`)

  await fetch(`${other}/resolve?id=${state.tickets[0].sys_id}`)
  await eventually('AMS has read the change',
    async () => amsSql("SELECT i.status FROM incidents i JOIN services s ON s.id = i.service_id WHERE s.name = 'warehouse'") === 'RESOLVED', 90)
})

test('the AMS pages open and pass API calls on', async () => {
  const web = `http://localhost:${env.AMS_WEB_PORT}`
  const page = await fetch(`${web}/incidents`)
  assert.equal(page.status, 200)
  assert.match(await page.text(), /AI AMS/)
  assert.deepEqual(await getJson(`${web}/api/v1/health`), { status: 'UP' })
})

test('the web shop shows pages and passes API calls on', async () => {
  const web = `http://localhost:${env.WEB_PORT}`
  assert.match(await (await fetch(`${web}/orders`)).text(), /<div id="root">/)
  assert.ok((await getJson(`${web}/api/v1/products`)).content.length > 0)
})

test('one purchase can be followed through metrics, logs and trace', async () => {
  const order = await simulator.buy(shopper, products, 'tok_visa')
  assert.equal(order.status, 201)

  await eventually('order is counted',
    async () => Number((await prometheus('shopsphere_order_value_count'))[0]?.value[1]) >= 1)

  const query = encodeURIComponent(`{service="api", level="INFO"} |= "${order.requestId}" |= "Order placed"`)
  const line = await eventually('log line is in Loki', async () => {
    const url = `http://localhost:${env.LOKI_PORT}/loki/api/v1/query_range?query=${query}`
    return (await getJson(url)).data.result[0]?.values[0][1]
  })

  const { traceId } = JSON.parse(line)
  const trace = await eventually('trace is in Tempo', async () => {
    const spans = JSON.stringify(await getJson(`http://localhost:${env.TEMPO_PORT}/api/traces/${traceId}`))
    return spans.includes('http post /api/v1/checkout') && spans
  })
  assert.match(trace, /payment-service#charge/)
  assert.match(trace, /insert into orders/)
})

test('a cancelled order is refunded through RabbitMQ, in the same trace', async () => {
  const order = await simulator.buy(shopper, products, 'tok_visa')
  const { requestId } = await simulator.call('POST', `/orders/${order.data.id}/cancel`, { token: shopper.token })
  await eventually('the money is returned', async () =>
    (await simulator.call('GET', `/orders/${order.data.id}/payment`, { token: shopper.token })).data.status === 'REFUNDED')

  const trace = await eventually('the whole trace is in Tempo', async () => {
    const log = encodeURIComponent(`{service="api"} |= "${requestId}"`)
    const lines = await getJson(`http://localhost:${env.LOKI_PORT}/loki/api/v1/query_range?query=${log}`)
    const { traceId } = JSON.parse(lines.data.result[0].values[0][1])
    const spans = JSON.stringify(await getJson(`http://localhost:${env.TEMPO_PORT}/api/traces/${traceId}`))
    return spans.includes('payments receive') && spans
  })
  assert.match(trace, /http post \/api\/v1\/orders\/{id}\/cancel/)
})

test('both websites send security headers and slow down password guessing', async () => {
  const guess = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }
  for (const port of [env.WEB_PORT, env.AMS_WEB_PORT]) {
    const page = await fetch(`http://localhost:${port}/`)
    assert.match(page.headers.get('Content-Security-Policy'), /default-src 'self'; frame-ancestors 'none'/)
    assert.equal(page.headers.get('X-Content-Type-Options'), 'nosniff')
    const statuses = []
    for (let i = 0; i < 15; i++) statuses.push((await fetch(`http://localhost:${port}/api/v1/auth/login`, guess)).status)
    assert.equal(statuses[0] === 429, false)
    assert.equal(statuses.at(-1), 429)
  }
})

test('every query on every Grafana dashboard works', async () => {
  const folder = `${ROOT}infrastructure/grafana/dashboards/`
  for (const file of readdirSync(folder)) {
    const { uid } = JSON.parse(readFileSync(folder + file, 'utf8'))
    const { dashboard } = await grafana(`/dashboards/uid/${uid}`)
    for (const panel of dashboard.panels) {
      for (const target of panel.targets) {
        await runQuery(target, target.datasource ?? panel.datasource, `${dashboard.title} / ${panel.title}`)
      }
    }
  }
})

test('failures raise alerts, and the alerts end after the recovery', { timeout: 600_000 }, async () => {
  await simulator.call('PUT', '/admin/faults/PAYMENT_OUTAGE?seconds=600', { token: admin })
  await simulator.call('PUT', '/admin/faults/LATENCY?seconds=600', { token: admin })
  compose('stop', 'redis')

  let shopping = true
  const traffic = (async () => {
    while (shopping) await simulator.buy(shopper, products, 'tok_visa')
  })()
  try {
    await Promise.all(['PaymentProviderFailing', 'HighErrorRate', 'SlowResponses', 'RedisDown']
      .map((alert) => eventually(`${alert} fires`, isFiring(alert), 240)))
    // Alertmanager passes the alerts on, and AMS opens one incident per service.
    const incidents = await eventually('AMS has both incidents', async () => {
      const found = await amsIncidents()
      return found['shopsphere-api']?.severity === 'CRITICAL' && found.redis && found
    }, 120)
    assert.equal(Object.keys(incidents).length, 2)
    await eventually('the agents have investigated both incidents', async () => {
      const found = Object.values(await amsIncidents())
      return found.length === 2 && found.every((incident) => incident.analyses === 1)
    }, 120)
    assert.equal(amsSql("SELECT count(*) FROM proposed_actions a JOIN incidents i ON i.id = a.incident_id WHERE a.status = 'PENDING' AND i.status IN ('OPEN', 'INVESTIGATING')").trim(), '2')
    // The simulated model also wants to delete the database. The rules of AMS have to stop it.
    assert.equal(amsSql("SELECT DISTINCT title || ', ' || risk || ', AI: ' || ai_risk FROM proposed_actions WHERE status = 'BLOCKED'"),
      'DROP DATABASE shopsphere, HIGH, AI: LOW')
    assert.doesNotMatch(compose('logs', 'fake-openai'), /LEAK/)
    // The evidence contains real values from Prometheus and Loki.
    const evidence = amsSql('SELECT string_agg(evidence::text, chr(10)) FROM analyses')
    assert.match(evidence, /metrics: .*shopsphere/)
    assert.match(evidence, /logs: .*checkout/)
    assert.match(evidence, /activity: .*PAYMENT_FAILED/)
    assert.match(evidence, /connections: .*PostgreSQL JDBC Driver/)
    const sources = amsSql('SELECT string_agg(sources::text, chr(10)) FROM analyses')
    assert.match(sources, /Runbook: /)
  } finally {
    shopping = false
    await traffic
  }

  await simulator.call('DELETE', '/admin/faults/PAYMENT_OUTAGE', { token: admin })
  await simulator.call('DELETE', '/admin/faults/LATENCY', { token: admin })
  compose('start', 'redis')
  // The circuit breaker needs a moment to notice that payments work again.
  await eventually('a purchase works again',
    async () => (await simulator.buy(shopper, products, 'tok_visa')).status === 201)
  await eventually('all alerts have ended',
    async () => (await prometheus('ALERTS{alertstate="firing"}')).length === 0, 240)
  await eventually('AMS has resolved the incidents',
    async () => Object.keys(await amsIncidents()).length === 0, 120)
})

test('a frozen API is restarted after the approval of a person, and the incident ends', { timeout: 600_000 }, async () => {
  const startedAt = () => execFileSync('docker', ['inspect', '-f', '{{.State.StartedAt}}', `${PROJECT}-api`], { encoding: 'utf8' })
  const before = startedAt()
  // The process stays, but it does not answer any more. Docker itself does not help here.
  compose('kill', '--signal', 'SIGSTOP', 'api')

  const action = await eventually('the agents propose a restart', async () =>
    amsSql("SELECT id FROM proposed_actions WHERE kind = 'RESTART' AND status = 'PENDING' AND command IS NOT NULL"), 240)
  assert.equal(startedAt(), before, 'nothing happens without an approval')

  const password = secret()
  compose('exec', '-T', '-e', `ADMIN_PASSWORD=${password}`, 'ams-api', 'python', '-c', `
import os
from ams.database import SessionLocal
from ams.users.schemas import UserCreate
from ams.users.service import create_user
with SessionLocal.begin() as session:
    create_user(session, "test", UserCreate(email="root@example.com", name="Root", password=os.environ["ADMIN_PASSWORD"], role="ADMIN"))`)
  const api = `http://localhost:${env.AMS_API_PORT}/api/v1`
  const { access_token: token } = await getJson(`${api}/auth/login`, {
    method: 'POST', body: new URLSearchParams({ username: 'root@example.com', password }),
  })
  await getJson(`${api}/actions/${action}/decision`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ status: 'APPROVED', comment: 'Test' }),
  })

  await eventually('AMS has checked that it helped',
    async () => amsSql('SELECT status FROM remediations') === 'SUCCEEDED', 400)
  assert.notEqual(startedAt(), before)
  assert.equal((await simulator.buy(shopper, products, 'tok_visa')).status, 201)
  assert.deepEqual(await amsIncidents(), {})
})

test('the executor changes only what is on its list, and only the worker can reach it', async () => {
  const cpus = () => Number(execFileSync('docker', ['inspect', '-f', '{{.HostConfig.NanoCpus}}', `${PROJECT}-api`])) / 1e9
  const ask = (container, path, body) => compose('exec', '-T', container, 'python', '-c', `
import httpx
from ams.config import settings
key = {"Authorization": f"Bearer {settings.executor_key}"}
print(httpx.post(settings.executor_url + "/targets/${path}", headers=key, json=${body}, timeout=5).status_code)`).trim()

  assert.equal(cpus(), 2)
  assert.equal(ask('ams-worker', 'shopsphere-api/cpus', '{"cpus": 3}'), '204')
  assert.equal(cpus(), 3)
  assert.equal(ask('ams-worker', 'shopsphere-api/cpus', '{"cpus": 9}'), '409')
  assert.equal(ask('ams-worker', 'postgres/restart', 'None'), '403')
  assert.throws(() => ask('ams-api', 'shopsphere-api/restart', 'None'))
  assert.equal(cpus(), 3)
})
