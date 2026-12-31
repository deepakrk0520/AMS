import { Link, useSearchParams } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import Badge from '../components/Badge.jsx'
import FilterSelect from '../components/FilterSelect.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { listDeliveries, listIntegrations, retryDelivery } from '../services/integrationService.js'
import { formatDate } from '../utils/format.js'

/** Which systems are connected, and which messages have not arrived there? */
export default function Integrations() {
  const [params] = useSearchParams()
  const status = params.get('status') || undefined
  const page = params.get('page') ?? 1

  async function load() {
    const [integrations, deliveries] = await Promise.all([listIntegrations(), listDeliveries(status, page)])
    return { integrations, deliveries }
  }

  const { data, error, reload } = useFetch(load, [status, page], { refreshSeconds: 30 })
  if (!data) return <LoadingOrError error={error} />

  return (
    <>
      <title>Integrations | AI AMS</title>
      <h1>Integrations</h1>
      <Alert>{error}</Alert>
      <section className="panel">
        <h2>Connected systems</h2>
        {data.integrations.length === 0 && <p className="muted">None. They are switched on in the settings of AMS.</p>}
        <ul>
          {data.integrations.map(({ name, pending, failed }) => (
            <li key={name}>{name}: {pending} waiting, {failed} failed</li>
          ))}
        </ul>
      </section>
      <section className="panel">
        <h2>Messages</h2>
        <FilterSelect label="Status" name="status" options={['PENDING', 'DELIVERED', 'FAILED']} />
        <table>
          <thead>
            <tr><th>Time</th><th>System</th><th>Event</th><th>Status</th><th>Attempts</th><th>Error</th><th></th></tr>
          </thead>
          <tbody>
            {data.deliveries.items.map((delivery) => (
              <DeliveryRow key={delivery.id} delivery={delivery} onRetried={reload} />
            ))}
          </tbody>
        </table>
        {data.deliveries.total === 0 && <p className="muted">No messages.</p>}
        <Pagination total={data.deliveries.total} />
      </section>
    </>
  )
}

function DeliveryRow({ delivery, onRetried }) {
  const retry = useAction(async () => {
    await retryDelivery(delivery.id)
    onRetried()
  })
  return (
    <tr>
      <td>{formatDate(delivery.created_at)}</td>
      <td>{delivery.channel}</td>
      <td><Link to={`/incidents/${delivery.incident_id}`}>{delivery.event}</Link></td>
      <td><Badge value={delivery.status} /></td>
      <td>{delivery.attempts}</td>
      <td>{retry.error || delivery.error}</td>
      <td>
        {delivery.status === 'FAILED' && (
          <button className="btn btn-secondary" disabled={retry.pending} onClick={() => retry.run()}>Try again</button>
        )}
      </td>
    </tr>
  )
}
