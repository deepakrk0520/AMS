import { Link, useOutletContext, useSearchParams } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { listNotifications, markAllRead } from '../services/activityService.js'
import { formatDate } from '../utils/format.js'

export default function Notifications() {
  const { reloadUnread } = useOutletContext()
  const [params] = useSearchParams()
  const page = params.get('page') ?? 1
  const { data: notifications, error, reload } = useFetch(() => listNotifications(page), [page], { refreshSeconds: 30 })
  const markRead = useAction(async () => {
    await markAllRead()
    reload()
    reloadUnread()
  })
  if (!notifications) return <LoadingOrError error={error} />

  return (
    <>
      <title>Notifications | AI AMS</title>
      <div className="title-row">
        <h1>Notifications</h1>
        <button className="btn btn-secondary" disabled={markRead.pending} onClick={markRead.run}>Mark all as read</button>
      </div>
      <Alert>{error || markRead.error}</Alert>
      <section className="panel">
        {notifications.total === 0 && <p className="muted">No notifications.</p>}
        <ul className="rows">
          {notifications.items.map((notification) => (
            <li key={notification.id} className={notification.read_at ? '' : 'unread'}>
              <Link className="grow" to={`/incidents/${notification.incident_id}`}>{notification.message}</Link>
              {!notification.read_at && <span className="badge badge-amber">New</span>}
              <span className="muted">{formatDate(notification.created_at)}</span>
            </li>
          ))}
        </ul>
        <Pagination total={notifications.total} />
      </section>
    </>
  )
}
