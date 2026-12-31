import { Outlet, useLocation } from 'react-router-dom'
import { useFetch } from '../hooks/useFetch.js'
import { countUnread } from '../services/activityService.js'
import ErrorBoundary from './ErrorBoundary.jsx'
import Header from './Header.jsx'

export default function Layout() {
  const { pathname } = useLocation()
  const { data: unread, reload: reloadUnread } = useFetch(countUnread, [], { refreshSeconds: 30 })

  // Pages reach reloadUnread with useOutletContext().
  return (
    <>
      <Header unread={unread} />
      <main className="container">
        {/* The key gives every page a fresh boundary. */}
        <ErrorBoundary key={pathname}>
          <Outlet context={{ reloadUnread }} />
        </ErrorBoundary>
      </main>
    </>
  )
}
