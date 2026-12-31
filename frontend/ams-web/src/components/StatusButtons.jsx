import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { changeStatus, updateIncident } from '../services/incidentService.js'
import Alert from './Alert.jsx'

// Which steps are possible from each status. The API has the same rules.
const STEPS = {
  OPEN: { INVESTIGATING: 'Start investigating', RESOLVED: 'Resolve' },
  INVESTIGATING: { RESOLVED: 'Resolve' },
  RESOLVED: { INVESTIGATING: 'Reopen', CLOSED: 'Close' },
  CLOSED: {},
}

export default function StatusButtons({ incident, onChanged }) {
  const { user } = useAuth()
  const move = useAction(async (status) => {
    await changeStatus(incident.id, status)
    onChanged()
  })
  const assign = useAction(async (userId) => {
    await updateIncident(incident.id, { assignee_id: userId })
    onChanged()
  })
  const mine = incident.assignee?.id === user.id

  return (
    <>
      <div className="actions">
        {Object.entries(STEPS[incident.status]).map(([status, label]) => (
          <button key={status} className="btn" disabled={move.pending} onClick={() => move.run(status)}>{label}</button>
        ))}
        <button className="btn btn-secondary" disabled={assign.pending} onClick={() => assign.run(mine ? null : user.id)}>
          {mine ? 'Give back' : 'Assign to me'}
        </button>
      </div>
      <Alert>{move.error || assign.error}</Alert>
    </>
  )
}
