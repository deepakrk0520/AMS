import { Link } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import IncidentList from '../components/IncidentList.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { listActions } from '../services/actionService.js'
import { listIncidents } from '../services/incidentService.js'
import { listServices } from '../services/serviceService.js'

/** Asks four questions at the same time and waits for all answers. */
async function loadDashboard() {
  const [open, investigating, down, approvals] = await Promise.all([
    listIncidents({ status: 'OPEN' }),
    listIncidents({ status: 'INVESTIGATING' }),
    listServices('DOWN'),
    listActions({ status: 'PENDING' }),
  ])
  return { open, investigating, down, approvals }
}

export default function Dashboard() {
  const { data, error } = useFetch(loadDashboard, [], { refreshSeconds: 30 })
  if (!data) return <LoadingOrError error={error} />
  const { open, investigating, down, approvals } = data

  return (
    <>
      <title>Dashboard | AI AMS</title>
      <h1>Dashboard</h1>
      <Alert>{error}</Alert>
      <div className="tiles">
        <Tile label="Open incidents" value={open.total} to="/incidents?status=OPEN" />
        <Tile label="Being investigated" value={investigating.total} to="/incidents?status=INVESTIGATING" />
        <Tile label="Services down" value={down.total} to="/services?status=DOWN" />
        <Tile label="Waiting for approval" value={approvals.total} to="/approvals" />
      </div>
      <section className="panel">
        <h2>Nobody is working on these yet</h2>
        <IncidentList incidents={open.items.slice(0, 5)} />
      </section>
      <section className="panel">
        <h2>Being investigated</h2>
        <IncidentList incidents={investigating.items.slice(0, 5)} />
      </section>
    </>
  )
}

function Tile({ label, value, to }) {
  return (
    <Link className={`tile${value > 0 ? ' tile-attention' : ''}`} to={to}>
      <strong>{value}</strong> {label}
    </Link>
  )
}
