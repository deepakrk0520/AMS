import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import Badge from '../components/Badge.jsx'
import FilterSelect from '../components/FilterSelect.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import ServiceForm from '../components/ServiceForm.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { listServices } from '../services/serviceService.js'
import { formatDate } from '../utils/format.js'

export default function Services() {
  const { isAdmin } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const status = params.get('status') || undefined
  const { data: services, error } = useFetch(() => listServices(status), [status], { refreshSeconds: 30 })
  if (!services) return <LoadingOrError error={error} />

  return (
    <>
      <title>Services | AI AMS</title>
      <h1>Services</h1>
      <Alert>{error}</Alert>
      <FilterSelect label="Status" name="status" options={['UP', 'DOWN', 'UNKNOWN']} />
      <section className="panel">
        <table>
          <thead>
            <tr><th>Service</th><th>Status</th><th>Owner</th><th>Last checked</th></tr>
          </thead>
          <tbody>
            {services.items.map((service) => (
              <tr key={service.id}>
                <td><Link to={`/services/${service.id}`}>{service.name}</Link></td>
                <td><Badge value={service.status} /></td>
                <td>{service.owner || '–'}</td>
                <td>{service.last_checked_at ? formatDate(service.last_checked_at) : 'Never'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {services.total === 0 && <p className="muted">No services. The first alert of a service adds it here.</p>}
      </section>
      {isAdmin && (
        <details className="panel">
          <summary>Add service</summary>
          <ServiceForm onSaved={(service) => navigate(`/services/${service.id}`)} />
        </details>
      )}
    </>
  )
}
