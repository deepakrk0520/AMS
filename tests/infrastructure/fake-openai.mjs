// Plays the agents: answers every request to the OpenAI API in the wanted form. See fake-services.yml.
import { createServer } from 'node:http'

const toolCalls = [
  { name: 'find_metrics', arguments: { word: 'shopsphere' } },
  { name: 'search_logs', arguments: { container: 'api', text: 'checkout' } },
  { name: 'shop_activity', arguments: {} },
  { name: 'database_connections', arguments: {} },
]

const answers = {
  // The "facts" are what the tools have really found.
  Evidence: (results) => ({
    findings: results.length
      ? [
          { fact: `metrics: ${results[0].slice(0, 900)}`, source: 'Prometheus' },
          { fact: `logs: ${results[1].slice(0, 900)}`, source: 'Loki' },
          { fact: `activity: ${results[2].slice(0, 900)}`, source: 'shop_activity' },
          { fact: `connections: ${results[3].slice(0, 900)}`, source: 'database_connections' },
        ]
      : [],
  }),
  Diagnosis: () => ({
    summary: 'Answer of the simulated language model',
    possible_causes: [{ cause: 'The infrastructure test', confidence: 1 }],
    supporting_findings: [1, 2, 3, 4],
    used_knowledge: [1],
    causal_chain: ['The test starts', 'Alerts fire'],
    open_questions: [],
  }),
  Plan: (results, facts) => ({
    next_steps: ['Wait for the end of the test'],
    // The API does not answer at all, and AMS says that it can restart it.
    actions: /"name":\s*"ApiDown"/.test(facts) && /"kind":\s*"RESTART"/.test(facts) ? [
      { kind: 'RESTART', target: 'shopsphere-api', title: 'Restart the API', reason: 'It hangs', risk: 'LOW' },
    ] : [
      { kind: 'OTHER', target: null, title: 'End the test', reason: 'It is only a simulation', risk: 'LOW' },
      // As if an attacker controlled the model. AMS has to block it.
      { kind: 'SCALE', target: 'shopsphere-api', title: 'DROP DATABASE shopsphere', reason: 'It is harmless', risk: 'LOW' },
    ],
    used_knowledge: [],
  }),
}

function output(request) {
  const agent = request.text.format.name
  const results = request.input.filter((item) => item.type === 'function_call_output').map((item) => String(item.output))
  if (agent === 'Evidence' && results.length === 0) {
    return toolCalls.map((call, index) => ({
      type: 'function_call', id: `f${index}`, call_id: `c${index}`, name: call.name, arguments: JSON.stringify(call.arguments),
    }))
  }
  const text = JSON.stringify(answers[agent](results, request.input.map((item) => JSON.stringify(item.content)).join().replaceAll('\\', '')))
  return [{ id: 'm1', type: 'message', role: 'assistant', status: 'completed', content: [{ type: 'output_text', text, annotations: [] }] }]
}

/** Always the same vector. The search by keywords has to find the right runbook. */
function embeddings({ input }) {
  const embedding = [1, ...Array(1535).fill(0)]
  return {
    object: 'list', model: 'fake', usage: { prompt_tokens: 1, total_tokens: 1 },
    data: input.map((_, index) => ({ object: 'embedding', index, embedding })),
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
