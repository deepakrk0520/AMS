import { NavLink, Outlet, useParams } from 'react-router-dom'
import Alert from '../../components/Alert.jsx'
import Badge from '../../components/Badge.jsx'
import LoadingOrError from '../../components/LoadingOrError.jsx'
import StatusButtons from '../../components/StatusButtons.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { useFetch } from '../../hooks/useFetch.js'
import { getIncident } from '../../services/incidentService.js'

/** Loads the incident and shows what all its tabs have in common. */
export default function IncidentLayout() {
  const { id } = useParams()
  const { isOperator } = useAuth()
  const { data: incident, error, reload } = useFetch(() => getIncident(id), [id], { refreshSeconds: 30 })
  if (!incident) return <LoadingOrError error={error} />
  const path = `/incidents/${id}`

  // The tabs receive the incident with useOutletContext().
  return (
    <>
      <title>{`${incident.title} | AI AMS`}</title>
      <h1>{incident.title}</h1>
      <p>
        <Badge value={incident.severity} /> <Badge value={incident.status} />{' '}
        {incident.service.name} · {incident.assignee ? `Assigned to ${incident.assignee.name}` : 'Not assigned'}
        {incident.ticket && ` · ServiceNow ${incident.ticket.number}`}
      </p>
      <Alert>{error}</Alert>
      {isOperator && <StatusButtons incident={incident} onChanged={reload} />}
      <nav className="tabs" aria-label="Incident">
        <NavLink to={path} end>Overview</NavLink>
        <NavLink to={`${path}/investigation`}>Investigation</NavLink>
        <NavLink to={`${path}/diagnosis`}>AI diagnosis</NavLink>
        <NavLink to={`${path}/actions`}>Actions</NavLink>
      </nav>
      <Outlet context={{ incident, reload }} />
    </>
  )
}
