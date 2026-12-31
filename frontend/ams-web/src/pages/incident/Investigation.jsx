import { useOutletContext } from 'react-router-dom'
import Alert from '../../components/Alert.jsx'
import CommentForm from '../../components/CommentForm.jsx'
import HealthChecks from '../../components/HealthChecks.jsx'
import IncidentList from '../../components/IncidentList.jsx'
import LoadingOrError from '../../components/LoadingOrError.jsx'
import Timeline from '../../components/Timeline.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useFetch } from '../../hooks/useFetch.js'
import { getTimeline, listIncidents } from '../../services/incidentService.js'
import { listHealthChecks } from '../../services/serviceService.js'
import { grafanaLink } from '../../utils/grafana.js'

/** Everything that helps to find the cause: what happened, health, logs, and earlier incidents. */
export default function Investigation() {
  const { incident } = useOutletContext()
  const { isOperator } = useAuth()

  async function load() {
    const [timeline, checks, incidents] = await Promise.all([
      getTimeline(incident.id),
      listHealthChecks(incident.service.id),
      listIncidents({ service_id: incident.service.id }),
    ])
    return { timeline, checks, others: incidents.items.filter((other) => other.id !== incident.id) }
  }

  // Loads again when the incident has been loaded again, so both always fit together.
  const { data, error, reload } = useFetch(load, [incident])
  if (!data) return <LoadingOrError error={error} />

  return (
    <>
      <Alert>{error}</Alert>
      <section className="panel">
        <h2>Timeline</h2>
        <Timeline entries={data.timeline} />
        {isOperator && <CommentForm incidentId={incident.id} onAdded={reload} />}
      </section>
      <section className="panel">
        <h2>Grafana, at the time of the incident</h2>
        <div className="actions">
          <a href={grafanaLink('shopsphere-logs', incident)} target="_blank" rel="noreferrer">Logs</a>
          <a href={grafanaLink('shopsphere-performance', incident)} target="_blank" rel="noreferrer">Performance</a>
          <a href={grafanaLink('shopsphere-infrastructure', incident)} target="_blank" rel="noreferrer">Infrastructure</a>
        </div>
      </section>
      <section className="panel">
        <h2>Latest health checks of {incident.service.name}</h2>
        <HealthChecks checks={data.checks.items.slice(0, 5)} />
      </section>
      <section className="panel">
        <h2>Other incidents of {incident.service.name}</h2>
        <IncidentList incidents={data.others.slice(0, 5)} />
      </section>
    </>
  )
}
