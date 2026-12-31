import { Link, useOutletContext } from 'react-router-dom'
import Alert from '../../components/Alert.jsx'
import Badge from '../../components/Badge.jsx'
import IncidentFields from '../../components/IncidentFields.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useAction } from '../../hooks/useAction.js'
import { updateIncident } from '../../services/incidentService.js'
import { formatDate } from '../../utils/format.js'

export default function Overview() {
  const { incident, reload } = useOutletContext()
  const { isOperator } = useAuth()
  const save = useAction(async (changes) => {
    await updateIncident(incident.id, changes)
    reload()
  })

  return (
    <>
      <section className="panel">
        <h2>Details</h2>
        <dl className="facts">
          <dt>Service</dt>
          <dd><Link to={`/services/${incident.service.id}`}>{incident.service.name}</Link></dd>
          <dt>Started</dt>
          <dd>{formatDate(incident.created_at)}</dd>
          {incident.resolved_at && <><dt>Resolved</dt><dd>{formatDate(incident.resolved_at)}</dd></>}
          {incident.description && <><dt>Description</dt><dd className="text">{incident.description}</dd></>}
        </dl>
      </section>

      <section className="panel">
        <h2>Alerts</h2>
        {incident.alerts.length === 0 && <p className="muted">No alerts. A person created this incident.</p>}
        <ul className="rows">
          {incident.alerts.map((alert) => (
            <li key={alert.id}>
              <div className="grow">
                {alert.name}: {alert.summary}
                <div className="muted">
                  {formatDate(alert.starts_at)}{alert.ends_at && ` to ${formatDate(alert.ends_at)}`}
                </div>
              </div>
              <Badge value={alert.severity} />
              <Badge value={alert.status} />
            </li>
          ))}
        </ul>
      </section>

      {isOperator && (
        <details className="panel">
          <summary>Edit incident</summary>
          <form onSubmit={save.submit}>
            <IncidentFields incident={incident} />
            <Alert>{save.error}</Alert>
            <button className="btn" disabled={save.pending}>Save changes</button>
          </form>
        </details>
      )}
    </>
  )
}
