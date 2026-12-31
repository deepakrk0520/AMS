import { formatWord } from '../utils/format.js'

const COLORS = {
  CRITICAL: 'red', HIGH: 'red', DOWN: 'red', FIRING: 'red', REJECTED: 'red', FAILED: 'red', BLOCKED: 'red',
  WARNING: 'amber', MEDIUM: 'amber', OPEN: 'amber', PENDING: 'amber',
  UP: 'green', RESOLVED: 'green', APPROVED: 'green', DELIVERED: 'green',
}

/** A status, severity or risk as a small coloured label. */
export default function Badge({ value }) {
  return <span className={`badge badge-${COLORS[value] ?? 'gray'}`}>{formatWord(value)}</span>
}
