const LABELS = { PENDING: 'WAITING FOR PAYMENT', PAYMENT_FAILED: 'PAYMENT FAILED' }
const BAD = ['CANCELLED', 'PAYMENT_FAILED']

export default function StatusBadge({ status }) {
  return <span className={`badge${BAD.includes(status) ? ' badge-danger' : ''}`}>{LABELS[status] ?? status}</span>
}
