export default function StatusBadge({ status }) {
  return <span className={`badge${status === 'CANCELLED' ? ' badge-danger' : ''}`}>{status}</span>
}
