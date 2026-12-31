import { formatDate } from '../utils/format.js'
import Badge from './Badge.jsx'

export default function HealthChecks({ checks }) {
  if (checks.length === 0) return <p className="muted">Not checked yet.</p>
  return (
    <table>
      <thead>
        <tr><th>Time</th><th>Result</th><th>Answer</th><th>Duration</th></tr>
      </thead>
      <tbody>
        {checks.map((check) => (
          <tr key={check.created_at}>
            <td>{formatDate(check.created_at)}</td>
            <td><Badge value={check.status} /></td>
            <td>{check.detail}</td>
            <td>{check.duration_ms} ms</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
