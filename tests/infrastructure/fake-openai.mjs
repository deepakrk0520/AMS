// Answers every request to the OpenAI API with the same analysis. See fake-openai.yml.
import { createServer } from 'node:http'

const analysis = {
  summary: 'Answer of the simulated language model',
  evidence: ['None, this is a test'],
  possible_causes: [{ cause: 'The infrastructure test', confidence: 1 }],
  next_steps: ['Wait for the end of the test'],
}

const response = {
  id: 'r1', object: 'response', created_at: 0, model: 'fake', status: 'completed',
  parallel_tool_calls: false, tool_choice: 'auto', tools: [],
  output: [{
    id: 'm1', type: 'message', role: 'assistant', status: 'completed',
    content: [{ type: 'output_text', text: JSON.stringify(analysis), annotations: [] }],
  }],
  usage: {
    input_tokens: 1, output_tokens: 1, total_tokens: 2,
    input_tokens_details: { cached_tokens: 0 }, output_tokens_details: { reasoning_tokens: 0 },
  },
}

createServer((request, answer) => {
  answer.setHeader('Content-Type', 'application/json')
  request.resume().on('end', () => answer.end(JSON.stringify(response)))
}).listen(8080)
