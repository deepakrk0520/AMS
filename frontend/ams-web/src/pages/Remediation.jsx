import { useSearchParams } from 'react-router-dom'
import ActionCard from '../components/ActionCard.jsx'
import Alert from '../components/Alert.jsx'
import Badge from '../components/Badge.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { getReport, listRemediations } from '../services/remediationService.js'
import { formatDate, formatWord } from '../utils/format.js'

export default function Remediation() {
  const [params] = useSearchParams()
  const page = params.get('page') ?? 1

  async function load() {
    const [report, actions] = await Promise.all([getReport(), listRemediations(page)])
    return { report, actions }
  }

  const { data, error, reload } = useFetch(load, [page], { refreshSeconds: 10 })
  if (!data) return <LoadingOrError error={error} />
  const { report, actions } = data

  return (
    <>
      <title>Remediation | AI AMS</title>
      <h1>Remediation</h1>
      <Alert>{error}</Alert>
      <p className="muted">
        {report.enabled
          ? 'Switched on: AMS runs approved actions that it knows.'
          : 'Switched off: AMS proposes, and people act.'}
      </p>
      <section className="panel">
        <h2>Results of the last 30 days</h2>
        {report.results.length === 0 && <p className="muted">AMS has not run anything yet.</p>}
        <ul>
          {report.results.map((result) => (
            <li key={`${result.kind} ${result.target} ${result.status}`}>
              {formatWord(result.kind)} {result.target}: {result.count} × <Badge value={result.status} />{' '}
              after {result.average_seconds} seconds on average
            </li>
          ))}
        </ul>
      </section>
      <section className="panel">
        <h2>Problems that come back</h2>
        {report.patterns.length === 0 && <p className="muted">None in 90 days.</p>}
        <ul>
          {report.patterns.map((pattern) => (
            <li key={`${pattern.service} ${pattern.alert}`}>
              {pattern.alert} at {pattern.service}: {pattern.incidents} incidents, last on {formatDate(pattern.last_at)}
            </li>
          ))}
        </ul>
      </section>
      {actions.items.map((action) => <ActionCard key={action.id} action={action} onDecided={reload} />)}
      <Pagination total={actions.total} />
    </>
  )
}
