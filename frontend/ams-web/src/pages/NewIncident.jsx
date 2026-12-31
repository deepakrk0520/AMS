import { useNavigate } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import IncidentFields from '../components/IncidentFields.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import SelectField from '../components/SelectField.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { createIncident } from '../services/incidentService.js'
import { listServices } from '../services/serviceService.js'

export default function NewIncident() {
  const navigate = useNavigate()
  const { data: services, error } = useFetch(() => listServices())
  const create = useAction(async (fields) => {
    const incident = await createIncident(fields)
    navigate(`/incidents/${incident.id}`)
  })
  if (!services) return <LoadingOrError error={error} />

  return (
    <section className="card">
      <title>New incident | AI AMS</title>
      <h1>New incident</h1>
      <p className="muted">For problems that no alert has noticed.</p>
      <form onSubmit={create.submit}>
        <SelectField label="Service" name="service_id" required>
          {services.items.map((service) => <option key={service.id} value={service.id}>{service.name}</option>)}
        </SelectField>
        <IncidentFields />
        <Alert>{create.error}</Alert>
        <button className="btn btn-block" disabled={create.pending}>Create incident</button>
      </form>
    </section>
  )
}
