// Plays ServiceNow, a chat and the receiver of a webhook. GET /state shows what has arrived. See fake-services.yml.
import { createServer } from 'node:http'

const tickets = {}
const chat = []
const webhooks = []
const TOKEN = 'token-of-the-fake-servicenow'

/** The part of ServiceNow's Table API that AMS uses. */
function serviceNow(request, url, fields) {
  if (request.headers.authorization !== `Bearer ${TOKEN}`) return [401, {}]
  if (request.method === 'GET') {
    const [, field, values] = url.searchParams.get('sysparm_query').match(/^(sys_id|correlation_id)(?:IN|=)(.*)$/)
    return [200, { result: Object.values(tickets).filter((ticket) => values.split(',').includes(ticket[field])) }]
  }
  const count = Object.keys(tickets).length + 1
  const id = request.method === 'POST' ? `id${count}` : url.pathname.split('/').at(-1)
  tickets[id] = { sys_id: id, number: `INC000${count}`, close_notes: '', ...tickets[id], ...fields }
  return [200, { result: tickets[id] }]
}

function answer(request, url, body) {
  switch (url.pathname) {
    case '/state':
      return [200, { tickets: Object.values(tickets), chat, webhooks }]
    case '/resolve': // a person closes the ticket in ServiceNow
      Object.assign(tickets[url.searchParams.get('id')], { state: '6', close_notes: 'Solved by a colleague' })
      return [200, {}]
    case '/oauth_token.do':
      return new URLSearchParams(body).get('client_secret') === process.env.CLIENT_SECRET
        ? [200, { access_token: TOKEN, expires_in: 1800 }] : [401, {}]
    case '/chat':
      chat.push(JSON.parse(body).text)
      return [200, {}]
    case '/webhook':
      webhooks.push({ body, headers: request.headers })
      return [200, {}]
    default:
      return serviceNow(request, url, body && JSON.parse(body))
  }
}

createServer(async (request, response) => {
  let body = ''
  for await (const part of request) body += part
  const [status, result] = answer(request, new URL(request.url, 'http://fake'), body)
  response.writeHead(status, { 'Content-Type': 'application/json' }).end(JSON.stringify(result))
}).listen(8080)
