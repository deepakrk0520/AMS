import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import NotFound from '../pages/NotFound.jsx'

/** Requires a signed-in user; otherwise redirects to /login and remembers where they were going. */
export function ProtectedRoute() {
  const { isAuthenticated, loading } = useAuth()
  const { pathname, search } = useLocation()
  if (loading) return <p className="status">Loading…</p>
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: pathname + search }} />
  return <Outlet />
}

/** Hides admin pages from customers. The backend enforces the role on every admin request. */
export function AdminRoute() {
  const { isAdmin } = useAuth()
  return isAdmin ? <Outlet /> : <NotFound />
}

/** For /login and /register: once signed in, users go to the page they came from, or to the shop. */
export function PublicOnlyRoute() {
  const { isAuthenticated, loading } = useAuth()
  const { state } = useLocation()
  if (loading) return <p className="status">Loading…</p>
  if (isAuthenticated) return <Navigate to={state?.from ?? '/'} replace />
  return <Outlet />
}
