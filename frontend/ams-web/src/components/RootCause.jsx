import { Link } from 'react-router-dom'
import { useFetch } from '../hooks/useFetch.js'
import { getRootCause } from '../services/incidentService.js'
import { formatDate } from '../utils/format.js'
import LoadingOrError from './LoadingOrError.jsx'

/** What AMS finds out without AI: problems of other services at the same time, and whether this happens often. */
export default function RootCause({ incidentId }) {
  const { data, error } = useFetch(() => getRootCause(incidentId), [incidentId], { refreshSeconds: 30 })
  if (!data) return <LoadingOrError error={error} />
  const { suspects, pattern } = data

  return (
    <section className="panel">
      <h2>Time, dependencies and history</h2>
      {suspects.length === 0 && <p className="muted">No other service had a problem at the same time.</p>}
      <ul>
        {suspects.map((suspect) => (
          <li key={suspect.incident_id}>
            <Link to={`/incidents/${suspect.incident_id}`}>{suspect.service}: {suspect.title}</Link>{' '}
            {suspect.is_dependency && <strong>This service depends on it. </strong>}
            <span className="muted">{describeTime(suspect.minutes_before)}</span>
          </li>
        ))}
      </ul>
      <p>
        {pattern.earlier_occurrences === 0
          ? 'The first time in 90 days.'
          : `Happened ${pattern.earlier_occurrences} times before in 90 days, the last time on ${formatDate(pattern.last_occurrence)}.`}
      </p>
    </section>
  )
}

const describeTime = (minutes) => (minutes < 0 ? `Began ${-minutes} minutes later` : `Began ${minutes} minutes earlier`)
