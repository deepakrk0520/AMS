import { formatWord } from '../utils/format.js'

const COLORS = {
  CRITICAL: 'red', HIGH: 'red', DOWN: 'red', FIRING: 'red', REJECTED: 'red', ROLLED_BACK: 'red', FAILED: 'red', BLOCKED: 'red',
  WARNING: 'amber', MEDIUM: 'amber', OPEN: 'amber', PENDING: 'amber',
  QUEUED: 'amber', RUNNING: 'amber', VERIFYING: 'amber', ROLLING_BACK: 'amber',
  UP: 'green', RESOLVED: 'green', APPROVED: 'green', DELIVERED: 'green', SUCCEEDED: 'green',
}

/** A status, severity or risk as a small coloured label. */
export default function Badge({ value }) {
  return <span className={`badge badge-${COLORS[value] ?? 'gray'}`}>{formatWord(value)}</span>
}
