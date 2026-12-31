import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { decide } from '../services/actionService.js'
import { formatDate, formatWord } from '../utils/format.js'
import Alert from './Alert.jsx'
import Badge from './Badge.jsx'
import TextArea from './TextArea.jsx'

/** An action that the AI proposes. Operators approve or reject it while it is pending. */
export default function ActionCard({ action, onDecided }) {
  const { isAdmin, isOperator } = useAuth()
  const highRisk = action.risk === 'HIGH'
  const mayApprove = isAdmin || action.approver !== 'ADMIN'
  const decision = useAction(async (fields) => {
    await decide(action.id, fields)
    onDecided()
  })

  return (
    <article className="panel">
      <h2>{action.title}</h2>
      <p>Risk: <Badge value={action.risk} /> Status: <Badge value={action.status} /></p>
      <p>{action.reason}</p>
      <details>
        <summary>Why this risk? {action.score} of 100 points</summary>
        <ul>{action.risk_reasons.map((reason) => <li key={reason}>{reason}</li>)}</ul>
        <p className="muted">The AI itself said: {formatWord(action.ai_risk)}. The rules of AMS decide.</p>
      </details>
      <p className="muted">
        Proposed by AI · {formatDate(action.created_at)} ·{' '}
        <Link to={`/incidents/${action.incident.id}`}>{action.incident.title}</Link>
      </p>

      {action.decided_by && (
        <p>Decided by {action.decided_by}, {formatDate(action.decided_at)}{action.comment && `: ${action.comment}`}</p>
      )}

      {action.status === 'BLOCKED' && <p>The rules of AMS forbid this action. Nobody can approve it here.</p>}

      {action.command && action.status !== 'BLOCKED' && <p><strong>After an approval, AMS does this itself:</strong> {action.command}</p>}
      {action.remediation && (
        <p>
          Result: <Badge value={action.remediation.status} /> {action.remediation.detail}
        </p>
      )}

      {isOperator && action.status === 'PENDING' && (
        // The clicked button adds its own name and value to the form: status=APPROVED or REJECTED.
        <form onSubmit={decision.submit}>
          <p className="muted">Please decide before {formatDate(action.expires_at)}.</p>
          {!mayApprove && <p>Only an admin can approve a high risk. You can reject it.</p>}
          <TextArea label={highRisk ? 'Comment (needed to approve a high risk)' : 'Comment (optional)'} name="comment" rows={2} />
          <Alert>{decision.error}</Alert>
          <div className="actions">
            {mayApprove && (
              <button className="btn" name="status" value="APPROVED" disabled={decision.pending}>
                {action.command ? 'Approve and run' : 'Approve'}
              </button>
            )}
            <button className="btn btn-danger" name="status" value="REJECTED" disabled={decision.pending}>Reject</button>
          </div>
        </form>
      )}
    </article>
  )
}
