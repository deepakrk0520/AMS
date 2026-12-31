import { Link } from 'react-router-dom'
import { formatDate } from '../utils/format.js'
import Badge from './Badge.jsx'

export default function IncidentList({ incidents }) {
  if (incidents.length === 0) return <p className="muted">No incidents.</p>
  return (
    <ul className="rows">
      {incidents.map((incident) => (
        <li key={incident.id}>
          <div className="grow">
            <Link to={`/incidents/${incident.id}`}>{incident.title}</Link>
            <div className="muted">
              {incident.service.name} · {formatDate(incident.created_at)} · {incident.assignee?.name ?? 'Not assigned'}
            </div>
          </div>
          <Badge value={incident.severity} />
          <Badge value={incident.status} />
        </li>
      ))}
    </ul>
  )
}
