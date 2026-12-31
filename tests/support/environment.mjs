// A separate copy of the whole environment for tests. Your normal containers and data are not touched.
// OpenAI, ServiceNow and the chat are simulated, so the tests cost nothing (fake-services.yml).

import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { setTimeout as sleep } from 'node:timers/promises'

export const ROOT = new URL('../../', import.meta.url).pathname
export const PROJECT = 'shopsphere-test'
export const secret = () => randomBytes(24).toString('hex')

export const env = {
  JWT_SECRET: secret(),
  ACTUATOR_PASSWORD: secret(),
  POSTGRES_PASSWORD: secret(),
  GRAFANA_ADMIN_USER: 'admin',
  GRAFANA_ADMIN_PASSWORD: secret(),
  AMS_DB_PASSWORD: secret(),
  AMS_JWT_SECRET: secret(),
  AMS_ALERT_WEBHOOK_TOKEN: secret(),
  AMS_AI_API_KEY: secret(),
  AMS_MCP_API_KEY: secret(),
  AMS_MCP_DB_PASSWORD: secret(),
  OPENAI_API_KEY: 'not-needed-see-fake-services.yml',
  AMS_REMEDIATION_ENABLED: 'true', AMS_EXECUTOR_KEY: secret(), API_CPUS: '2',
  AMS_MONITORING_TOKEN: secret(),
  AMS_SERVICENOW_URL: 'http://fake-integrations:8080', AMS_SERVICENOW_CLIENT_ID: 'ams', AMS_SERVICENOW_CLIENT_SECRET: secret(),
  AMS_CHAT_WEBHOOK_URL: 'http://fake-integrations:8080/chat',
  AMS_WEBHOOK_URL: 'http://fake-integrations:8080/webhook', AMS_WEBHOOK_SECRET: `whsec_${randomBytes(32).toString('base64')}`,
  FAKE_INTEGRATIONS_PORT: '28090',
  SPRING_PROFILES_ACTIVE: 'fault-simulation',
  TRACING_SAMPLING: '1.0',
  POSTGRES_PORT: '25432', REDIS_PORT: '26379', RABBITMQ_AMQP_PORT: '25672', RABBITMQ_MANAGEMENT_PORT: '25673',
  SERVER_PORT: '28080', WEB_PORT: '28088', PROMETHEUS_PORT: '29090', GRAFANA_PORT: '23000',
  AMS_POSTGRES_PORT: '25433', AMS_REDIS_PORT: '26380', AMS_API_PORT: '28000', AMS_WEB_PORT: '28089', AMS_AI_PORT: '28001', AMS_MCP_PORT: '28002', AMS_AI_POSTGRES_PORT: '25434', ALERTMANAGER_PORT: '29093',
  LOKI_PORT: '23100', TEMPO_PORT: '23200', OTLP_PORT: '24318',
}

const AMS_API = `http://localhost:${env.AMS_API_PORT}/api/v1`

// The simulator reads these when it is loaded.
process.env.API_URL = `http://localhost:${env.SERVER_PORT}`
process.env.POSTGRES_CONTAINER = `${PROJECT}-postgres`
process.env.SIMULATOR_PASSWORD = secret()
export const simulator = await import('../../scripts/simulate.mjs')

export function compose(...args) {
  return execFileSync('docker', ['compose', '-p', PROJECT, '-f', 'docker-compose.yml', '-f', 'tests/support/fake-services.yml',
    '--profile', 'app', '--profile', 'ams', '--profile', 'ai', '--profile', 'remediation', ...args],
    { cwd: ROOT, env: { ...process.env, ...env }, encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'], maxBuffer: 200_000_000 })
}

export async function getJson(url, options) {
  const response = await fetch(url, options)
  assert.ok(response.ok, `${response.status} from ${url}: ${response.ok || await response.text()}`)
  return response.json()
}

/** Telemetry arrives with a delay, so ask again until the answer is there. */
export async function eventually(what, check, seconds = 60) {
  const end = Date.now() + seconds * 1000
  while (Date.now() < end) {
    const result = await check().catch(() => undefined)
    if (result) return result
    await sleep(1000)
  }
  assert.fail(`Not within ${seconds} seconds: ${what}`)
}

export async function prometheus(query) {
  const url = `http://localhost:${env.PROMETHEUS_PORT}/api/v1/query?query=${encodeURIComponent(query)}`
  return (await getJson(url)).data.result
}

export const isFiring = (alert) => async () => (await prometheus(`ALERTS{alertname="${alert}",alertstate="firing"}`)).length > 0

export const amsSql = (query) => compose('exec', '-T', 'ams-postgres', 'psql', '-U', 'ams', '-Atc', query).trim()
export const shopSql = (query) => compose('exec', '-T', 'postgres', 'psql', '-U', 'shopsphere', '-Atc', query).trim()

/** The active incidents by service, for example { redis: { severity: 'CRITICAL', analyses: 1 } }. */
export async function amsIncidents() {
  return JSON.parse(amsSql(`
    SELECT coalesce(json_object_agg(s.name, json_build_object('severity', i.severity,
      'analyses', (SELECT count(*) FROM analyses a WHERE a.incident_id = i.id))), '{}')
    FROM incidents i JOIN services s ON s.id = i.service_id WHERE i.status IN ('OPEN', 'INVESTIGATING')`))
}

/** Creates an admin of AMS and returns the token. There is no API for the first admin, so that happens in the container. */
export async function amsAdmin(email, password) {
  compose('exec', '-T', '-e', `ADMIN_PASSWORD=${password}`, 'ams-api', 'python', '-c', `
import os
from ams.database import SessionLocal
from ams.users.schemas import UserCreate
from ams.users.service import create_user
with SessionLocal.begin() as session:
    create_user(session, "test", UserCreate(email="${email}", name="Admin", password=os.environ["ADMIN_PASSWORD"], role="ADMIN"))`)
  const { access_token: token } = await getJson(`${AMS_API}/auth/login`, {
    method: 'POST', body: new URLSearchParams({ username: email, password }),
  })
  return token
}

/** What a click on "Approve" does. */
export const approve = (token, action) => getJson(`${AMS_API}/actions/${action}/decision`, {
  method: 'POST',
  headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
  body: JSON.stringify({ status: 'APPROVED', comment: 'Test' }),
})

/** Starts the named services and what they need, or everything. Returns an admin of the shop, products with stock, and a customer. */
export async function start(...services) {
  compose('up', '-d', '--build', '--wait', '--wait-timeout', '300', ...services)
  const admin = await simulator.adminToken()
  const products = await simulator.prepareProducts(admin)
  const shopper = await simulator.newShopper()
  return { admin, products, shopper }
}

export function stop() {
  compose('down', '--volumes')
}
