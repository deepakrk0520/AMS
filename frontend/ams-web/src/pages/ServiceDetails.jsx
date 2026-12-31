import { useNavigate, useParams } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import Badge from '../components/Badge.jsx'
import HealthChecks from '../components/HealthChecks.jsx'
import IncidentList from '../components/IncidentList.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import ServiceForm from '../components/ServiceForm.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { listIncidents } from '../services/incidentService.js'
import { checkNow, deleteService, getService, listHealthChecks } from '../services/serviceService.js'

export default function ServiceDetails() {
  const { id } = useParams()
  const { isAdmin, isOperator } = useAuth()
  const navigate = useNavigate()

  async function load() {
    const [service, checks, incidents] = await Promise.all([
      getService(id),
      listHealthChecks(id),
      listIncidents({ service_id: id }),
    ])
    return { service, checks, incidents }
  }

  const { data, error, reload } = useFetch(load, [id], { refreshSeconds: 30 })
  const check = useAction(async () => {
    await checkNow(id)
    reload()
  })
  const remove = useAction(async () => {
    await deleteService(id)
    navigate('/services')
  })
  if (!data) return <LoadingOrError error={error} />
  const { service, checks, incidents } = data

  return (
    <>
      <title>{`${service.name} | AI AMS`}</title>
      <h1>{service.name} <Badge value={service.status} /></h1>
      <Alert>{error}</Alert>
      <p>{service.description}</p>
      <p className="muted">Owner: {service.owner || 'none'} · Health URL: {service.health_url ?? 'none'}</p>
      <p className="muted">Depends on: {service.depends_on.join(', ') || 'nothing'}</p>

      <section className="panel">
        <h2>Health checks</h2>
        <HealthChecks checks={checks.items} />
        <Alert>{check.error}</Alert>
        {isOperator && service.health_url && (
          <button className="btn" disabled={check.pending} onClick={check.run}>Check now</button>
        )}
      </section>
      <section className="panel">
        <h2>Latest incidents</h2>
        <IncidentList incidents={incidents.items.slice(0, 5)} />
      </section>
      {isAdmin && (
        <details className="panel">
          <summary>Edit or delete service</summary>
          <ServiceForm service={service} onSaved={reload} />
          <hr />
          <Alert>{remove.error}</Alert>
          <button className="btn btn-danger" disabled={remove.pending}
            onClick={() => window.confirm(`Delete ${service.name}?`) && remove.run()}>
            Delete service
          </button>
        </details>
      )}
    </>
  )
}
