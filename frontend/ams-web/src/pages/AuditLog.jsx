import { useSearchParams } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import FormField from '../components/FormField.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { listAuditLogs } from '../services/activityService.js'
import { formatDate } from '../utils/format.js'

export default function AuditLog() {
  const [params, setParams] = useSearchParams()
  const actor = params.get('actor') || undefined
  const page = params.get('page') ?? 1
  const { data: logs, error } = useFetch(() => listAuditLogs(actor, page), [actor, page])
  if (!logs) return <LoadingOrError error={error} />

  function search(event) {
    event.preventDefault()
    setParams(Object.fromEntries(new FormData(event.currentTarget)))
  }

  return (
    <>
      <title>Audit log | AI AMS</title>
      <h1>Audit log</h1>
      <Alert>{error}</Alert>
      <form className="search" onSubmit={search}>
        <FormField label="Who (email, alertmanager, monitoring, servicenow, ai or system)" name="actor" defaultValue={actor} />
        <button className="btn">Search</button>
      </form>
      <section className="panel">
        <table>
          <thead>
            <tr><th>Time</th><th>Who</th><th>What</th><th>Details</th></tr>
          </thead>
          <tbody>
            {logs.items.map((log) => (
              <tr key={log.id}>
                <td>{formatDate(log.created_at)}</td>
                <td>{log.actor}</td>
                <td>{log.action}</td>
                <td className="details">
                  {Object.entries(log.details).map(([name, value]) => <div key={name}>{name}: {String(value)}</div>)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {logs.total === 0 && <p className="muted">Nothing found.</p>}
        <Pagination total={logs.total} />
      </section>
    </>
  )
}
