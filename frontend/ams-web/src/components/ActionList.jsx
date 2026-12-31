import { useSearchParams } from 'react-router-dom'
import { useFetch } from '../hooks/useFetch.js'
import { listActions } from '../services/actionService.js'
import ActionCard from './ActionCard.jsx'
import Alert from './Alert.jsx'
import LoadingOrError from './LoadingOrError.jsx'
import Pagination from './Pagination.jsx'

/** Proposed actions, for one incident or for all. filters: { status, incident_id } */
export default function ActionList({ filters }) {
  const [params] = useSearchParams()
  const page = params.get('page') ?? 1
  const { data: actions, error, reload } = useFetch(
    () => listActions(filters, page),
    [filters.status, filters.incident_id, page],
    { refreshSeconds: 30 },
  )
  if (!actions) return <LoadingOrError error={error} />

  return (
    <>
      <Alert>{error}</Alert>
      <p className="muted">AMS carries out an approved action only where the card says so. Everything else is up to you.</p>
      {actions.items.length === 0 && <p className="status">No actions here. The AI backend will propose them.</p>}
      {actions.items.map((action) => <ActionCard key={action.id} action={action} onDecided={reload} />)}
      <Pagination total={actions.total} />
    </>
  )
}
