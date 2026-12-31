// The demo (P16): breaks the shop while people are buying, and shows how AMS finds and repairs it.
//
//   node scripts/demo.mjs                                       you approve in the browser
//   node scripts/demo.mjs --auto                                approves by itself, to try out the demo
//   node --env-file=.env scripts/demo.mjs --real-model          asks OpenAI instead of the simulated model. Costs money!
//
// Runs in its own containers (project shopsphere-test) and removes them at the end. Your data is not touched.

import { createInterface } from 'node:readline/promises'
import { setTimeout as sleep } from 'node:timers/promises'
import { amsAdmin, amsSql, approve, compose, env, eventually, secret, simulator, start, stop } from '../tests/support/environment.mjs'

const auto = process.argv.includes('--auto')
if (process.argv.includes('--real-model')) {
  env.OPENAI_API_KEY = process.env.OPENAI_API_KEY
  env.OPENAI_BASE_URL = 'https://api.openai.com/v1'
}
const web = `http://localhost:${env.AMS_WEB_PORT}`
const terminal = createInterface({ input: process.stdin, output: process.stdout })
let shopping = true

/** The failures. Each one says how it starts and how it ends. */
const failures = {
  1: {
    name: 'The API freezes. AMS restarts it after your approval',
    begin: () => compose('kill', '--signal', 'SIGSTOP', 'api'),
    async repair(incident, token) {
      const action = await eventually('a proposed action', async () =>
        amsSql(`SELECT id FROM proposed_actions WHERE incident_id = '${incident}' AND command IS NOT NULL`))
      say(`Approve the restart: ${web}/incidents/${incident}/actions`)
      if (auto) await approve(token, action)
      const remediation = (condition) => async () =>
        amsSql(`SELECT status FROM remediations WHERE action_id = '${action}' AND ${condition}`)
      await eventually('your approval', remediation('true'), 1800)
      say('Approved. The executor restarts the API')
      say(`AMS has checked the result: ${await eventually('the check', remediation('finished_at IS NOT NULL'), 700)}`)
    },
  },
  2: {
    name: 'The payment provider fails. AMS explains it, and you repair it',
    begin: (admin) => simulator.call('PUT', '/admin/faults/PAYMENT_OUTAGE?seconds=1800', { token: admin }),
    async repair(_, __, admin) {
      await pause('Press Enter to end the outage')
      await simulator.call('DELETE', '/admin/faults/PAYMENT_OUTAGE', { token: admin })
      say('The payment provider works again')
    },
  },
}

let began = Date.now()
const say = (text) => console.log(`${String(Math.round((Date.now() - began) / 1000)).padStart(4)} s  ${text}`)
const pause = (text) => auto || terminal.question(`${text} `)

async function shop(shopper, products) {
  while (shopping) {
    await simulator.buy(shopper, products, 'tok_visa').catch(() => {}) // the shop is broken on purpose
    await sleep(200)
  }
}

async function demonstrate({ name, begin, repair }, token, admin) {
  console.log(`\n${name}\n`)
  began = Date.now()
  await begin(admin)
  say('Broken')
  const incident = await eventually('an incident', async () =>
    amsSql("SELECT id FROM incidents WHERE status IN ('OPEN', 'INVESTIGATING') LIMIT 1"), 300)
  say(`Prometheus has noticed it, and AMS has opened an incident: ${web}/incidents/${incident}`)
  await eventually('a diagnosis', async () => amsSql(`SELECT id FROM analyses WHERE incident_id = '${incident}'`), 600)
  say(`The agents have a diagnosis: ${web}/incidents/${incident}/diagnosis`)
  await repair(incident, token, admin)
  await eventually('the end', async () => amsSql(`SELECT 1 FROM incidents WHERE id = '${incident}' AND status = 'RESOLVED'`), 600)
  say('The alerts have ended, and the incident is resolved')
}

try {
  console.log('Starting everything. This takes a few minutes, the first time longer.')
  const { admin, products, shopper } = await start()
  const password = secret()
  const token = await amsAdmin('demo@example.com', password)
  const crowd = shop(shopper, products)
  console.log(`
AMS      ${web}          demo@example.com   ${password}
Shop     http://localhost:${env.WEB_PORT}
Grafana  http://localhost:${env.GRAFANA_PORT}          admin              ${env.GRAFANA_ADMIN_PASSWORD}`)

  const choices = auto ? ['1', '2'] : []
  while (true) {
    const choice = auto ? choices.shift() : await terminal.question(
      `\n${Object.entries(failures).map(([key, { name }]) => `${key}  ${name}`).join('\n')}\nq  End and remove everything\n> `)
    if (!choice || choice === 'q') break
    if (failures[choice]) await demonstrate(failures[choice], token, admin)
  }
  shopping = false
  await crowd
} finally {
  terminal.close()
  stop()
}
