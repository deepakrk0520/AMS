import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { decide } from '../services/actionService.js'
import { formatDate } from '../utils/format.js'
import Alert from './Alert.jsx'
import Badge from './Badge.jsx'
import TextArea from './TextArea.jsx'

/** An action that the AI proposes. Operators approve or reject it while it is pending. */
export default function ActionCard({ action, onDecided }) {
  const { isOperator } = useAuth()
  const decision = useAction(async (fields) => {
    await decide(action.id, fields)
    onDecided()
  })

  return (
    <article className="panel">
      <h2>{action.title}</h2>
      <p>Risk: <Badge value={action.risk} /> Status: <Badge value={action.status} /></p>
      <p>{action.reason}</p>
      <p className="muted">
        Proposed by AI · {formatDate(action.created_at)} ·{' '}
        <Link to={`/incidents/${action.incident.id}`}>{action.incident.title}</Link>
      </p>

      {action.decided_by && (
        <p>Decided by {action.decided_by}, {formatDate(action.decided_at)}{action.comment && `: ${action.comment}`}</p>
      )}

      {isOperator && action.status === 'PENDING' && (
        // The clicked button adds its own name and value to the form: status=APPROVED or REJECTED.
        <form onSubmit={decision.submit}>
          <TextArea label="Comment (optional)" name="comment" rows={2} />
          <Alert>{decision.error}</Alert>
          <div className="actions">
            <button className="btn" name="status" value="APPROVED" disabled={decision.pending}>Approve</button>
            <button className="btn btn-danger" name="status" value="REJECTED" disabled={decision.pending}>Reject</button>
          </div>
        </form>
      )}
    </article>
  )
}
