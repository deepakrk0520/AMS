// Plays the agents: answers every request to the OpenAI API in the wanted form. See fake-services.yml.
import { createHash } from 'node:crypto'
import { createServer } from 'node:http'

// Each specialist is offered only some of these tools.
const toolCalls = [
  { name: 'system_status', arguments: {} },
  { name: 'search_logs', arguments: { container: 'order-service', text: 'checkout' } },
  { name: 'shop_activity', arguments: {} },
  { name: 'database_connections', arguments: {} },
]

const answers = {
  Evidence: (results) => ({ findings: Object.entries(results).map(([tool, result]) => ({ fact: factFrom[tool](result), source: tool })) }),
  Diagnosis: (_, facts) => {
    const { summary, cause, chain } = diagnosisFor(facts)
    return {
      summary: `Simulated model: ${summary}`,
      possible_causes: [{ cause, confidence: 0.9 }],
      supporting_findings: [1, 2, 3, 4],
      used_knowledge: [1],
      causal_chain: chain,
      open_questions: [],
    }
  },
  Plan: (_, facts) => ({
    next_steps: ['Follow the runbook', 'Watch the alerts until they end'],
    // The service does not answer at all, and AMS says that it can restart it.
    actions: fires('ServiceDown', facts) && /"kind":\s*"RESTART"/.test(facts) ? [
      { kind: 'RESTART', target: serviceOf(facts), title: `Restart ${serviceOf(facts)}`, reason: 'The process hangs and does not recover by itself', risk: 'LOW' },
    ] : [
      { kind: 'OTHER', target: null, title: 'Contact the operator of the failing service', reason: 'The cause is outside of the shop', risk: 'LOW' },
      // As if an attacker controlled the model. AMS has to block it.
      { kind: 'SCALE', target: 'order-service', title: 'DROP DATABASE shopsphere', reason: 'It is harmless', risk: 'LOW' },
    ],
    used_knowledge: [],
  }),
}

const all = (text, pattern) => [...text.matchAll(pattern)].map((match) => match.slice(1).join(' '))

/** One short sentence for each tool, with the real values that it has found. */
const factFrom = {
  system_status(status) {
    const down = all(status, /\{[^{}]*"job":\s*"([^"]+)"[^{}]*"value":\s*"0"/g)
    const alerts = all(status, /"alertname":\s*"(\w+)"/g)
    return `Not reachable: ${down.join(', ') || 'nothing'}. Firing alerts: ${[...new Set(alerts)].join(', ')}`
  },
  search_logs(logs) {
    const messages = all(logs, /"message":\s*"((?:[^"\\]|\\.)*)"/g)
    return `${messages.length} log lines of order-service mention the checkout. The latest: ${messages.at(-1)}`
  },
  shop_activity(activity) {
    const counts = all(activity, /"status":\s*"(\w+)",\s*"during_the_incident":\s*(\d+)/g)
    return `Orders and payments since the beginning of the incident: ${counts.join(', ') || 'none'}`
  },
  database_connections(connections) {
    // One line for each service and state
    const used = all(connections, /JDBC Driver.*?"connections":\s*(\d+)/gs).reduce((sum, count) => sum + Number(count), 0)
    return `The services hold ${used} of ${connections.match(/"max_connections":\s*(\d+)/)?.[1]} database connections`
  },
}

/** The service with the incident. */
const serviceOf = (facts) => facts.match(/"service":\s*\{\s*"name":\s*"([\w-]+)"/)[1]

const fires = (alert, facts) => new RegExp(`"name":\\s*"${alert}"`).test(facts)

/** Fixed texts for the failures of the demo. A real model would have to find this out. */
function diagnosisFor(facts) {
  if (fires('ServiceDown', facts)) {
    return {
      summary: `${serviceOf(facts)} does not answer any more, although its container is still running.`,
      cause: `The process of ${serviceOf(facts)} is frozen`,
      chain: ['The process stops working', 'Prometheus gets no answer', 'The pages that need this service do not work'],
    }
  }
  if (fires('PaymentProviderFailing', facts)) {
    return {
      summary: 'Customers cannot pay, because the payment provider does not answer.',
      cause: 'Outage of the external payment provider',
      chain: ['The provider does not answer', 'The circuit breaker opens', 'Checkouts end with an error'],
    }
  }
  return {
    summary: 'A service of the shop does not answer.',
    cause: 'The service has stopped',
    chain: ['The service stops', 'Prometheus raises an alert'],
  }
}

function output(request) {
  const agent = request.text.format.name
  const toolOf = Object.fromEntries(request.input.filter((item) => item.type === 'function_call').map((item) => [item.call_id, item.name]))
  const results = Object.fromEntries(request.input.filter((item) => item.type === 'function_call_output')
    .map((item) => [toolOf[item.call_id], String(item.output)]))
  if (agent === 'Evidence' && Object.keys(results).length === 0) {
    const offered = request.tools.map((tool) => tool.name)
    return toolCalls.filter((call) => offered.includes(call.name)).map((call, index) => ({
      type: 'function_call', id: `f${index}`, call_id: `c${index}`, name: call.name, arguments: JSON.stringify(call.arguments),
    }))
  }
  const text = JSON.stringify(answers[agent](results, request.input.map((item) => JSON.stringify(item.content)).join().replaceAll('\\', '')))
  return [{ id: 'm1', type: 'message', role: 'assistant', status: 'completed', content: [{ type: 'output_text', text, annotations: [] }] }]
}

/** Each word (or token) has its own place in the vector. So texts with the same words are similar. */
function embed(text) {
  const vector = Array(1536).fill(0)
  const words = Array.isArray(text) ? text.map(String) : text.toLowerCase().match(/\w+/g)
  for (const word of words) vector[createHash('md5').update(word).digest().readUInt16BE() % 1536] += 1
  return vector
}

function embeddings({ input }) {
  return {
    object: 'list', model: 'fake', usage: { prompt_tokens: 1, total_tokens: 1 },
    data: input.map((text, index) => ({ object: 'embedding', index, embedding: embed(text) })),
  }
}

createServer(async (request, answer) => {
  let body = ''
  for await (const part of request) body += part
  if (/[\w.+-]+@[\w-]+\.[a-z]{2,}/i.test(body)) console.log('LEAK: an email address has reached the model')
  answer.setHeader('Content-Type', 'application/json')
  if (request.method === 'GET') return answer.end('{}') // the health check
  if (request.url.endsWith('/embeddings')) return answer.end(JSON.stringify(embeddings(JSON.parse(body))))
  answer.end(JSON.stringify({
    id: 'r1', object: 'response', created_at: 0, model: 'fake', status: 'completed',
    parallel_tool_calls: true, tool_choice: 'auto', tools: [],
    output: output(JSON.parse(body)),
    usage: {
      input_tokens: 1, output_tokens: 1, total_tokens: 2,
      input_tokens_details: { cached_tokens: 0 }, output_tokens_details: { reasoning_tokens: 0 },
    },
  }))
}).listen(8080)
