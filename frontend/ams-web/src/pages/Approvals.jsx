import { Link, useSearchParams } from 'react-router-dom'
import ActionList from '../components/ActionList.jsx'

const TABS = { PENDING: 'Waiting', APPROVED: 'Approved', REJECTED: 'Rejected', EXPIRED: 'Expired', BLOCKED: 'Blocked' }

export default function Approvals() {
  const [params] = useSearchParams()
  const status = params.get('status') ?? 'PENDING'

  return (
    <>
      <title>Approvals | AI AMS</title>
      <h1>Approvals</h1>
      <nav className="tabs" aria-label="Approvals">
        {Object.entries(TABS).map(([value, label]) => (
          <Link key={value} to={`/approvals?status=${value}`} className={value === status ? 'active' : ''}
            aria-current={value === status ? 'page' : undefined}>
            {label}
          </Link>
        ))}
      </nav>
      <ActionList filters={{ status }} />
    </>
  )
}
