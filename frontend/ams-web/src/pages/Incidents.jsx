import { Link, useSearchParams } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import FilterSelect from '../components/FilterSelect.jsx'
import IncidentList from '../components/IncidentList.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { listIncidents } from '../services/incidentService.js'

export default function Incidents() {
  const { isOperator } = useAuth()
  const [params] = useSearchParams()
  const status = params.get('status') || undefined
  const severity = params.get('severity') || undefined
  const page = params.get('page') ?? 1
  const { data: incidents, error } = useFetch(
    () => listIncidents({ status, severity }, page),
    [status, severity, page],
    { refreshSeconds: 30 },
  )

  return (
    <>
      <title>Incidents | AI AMS</title>
      <div className="title-row">
        <h1>Incidents</h1>
        {isOperator && <Link className="btn" to="/incidents/new">New incident</Link>}
      </div>
      <div className="field-row">
        <FilterSelect label="Status" name="status" options={['OPEN', 'INVESTIGATING', 'RESOLVED', 'CLOSED']} />
        <FilterSelect label="Severity" name="severity" options={['CRITICAL', 'WARNING', 'INFO']} />
      </div>
      {incidents ? (
        <section className="panel">
          <Alert>{error}</Alert>
          <IncidentList incidents={incidents.items} />
          <Pagination total={incidents.total} />
        </section>
      ) : <LoadingOrError error={error} />}
    </>
  )
}
