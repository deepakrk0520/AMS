// Plays the agents: answers every request to the OpenAI API in the wanted form. See fake-openai.yml.
import { createServer } from 'node:http'

const toolCalls = [
  { name: 'find_metrics', arguments: { word: 'shopsphere' } },
  { name: 'search_logs', arguments: { container: 'api', text: 'checkout' } },
]

const answers = {
  // The "facts" are what the tools have really found.
  Evidence: (results) => ({
    findings: results.length
      ? [
          { fact: `metrics: ${results[0].slice(0, 900)}`, source: 'Prometheus' },
          { fact: `logs: ${results[1].slice(0, 900)}`, source: 'Loki' },
        ]
      : [],
  }),
  Diagnosis: () => ({
    summary: 'Answer of the simulated language model',
    possible_causes: [{ cause: 'The infrastructure test', confidence: 1 }],
    supporting_findings: [1, 2],
    open_questions: [],
  }),
  Plan: () => ({
    next_steps: ['Wait for the end of the test'],
    actions: [{ title: 'End the test', reason: 'It is only a simulation', risk: 'LOW' }],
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
  const text = JSON.stringify(answers[agent](results))
  return [{ id: 'm1', type: 'message', role: 'assistant', status: 'completed', content: [{ type: 'output_text', text, annotations: [] }] }]
}

createServer(async (request, answer) => {
  let body = ''
  for await (const part of request) body += part
  answer.setHeader('Content-Type', 'application/json')
  if (request.method === 'GET') return answer.end('{}') // the health check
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
