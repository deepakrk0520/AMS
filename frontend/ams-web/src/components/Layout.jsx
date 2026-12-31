import { Outlet } from 'react-router-dom'
import { useFetch } from '../hooks/useFetch.js'
import { countUnread } from '../services/activityService.js'
import Header from './Header.jsx'

export default function Layout() {
  const { data: unread, reload: reloadUnread } = useFetch(countUnread, [], { refreshSeconds: 30 })

  // Pages reach reloadUnread with useOutletContext().
  return (
    <>
      <Header unread={unread} />
      <main className="container">
        <Outlet context={{ reloadUnread }} />
      </main>
    </>
  )
}
