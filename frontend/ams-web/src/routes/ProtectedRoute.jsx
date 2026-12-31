import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import NotFound from '../pages/NotFound.jsx'

// These guards only make the app nicer to use. The API checks the role on every request itself.

/** Requires a signed-in user; otherwise redirects to /login and remembers where they were going. */
export function ProtectedRoute() {
  const { isAuthenticated, loading } = useAuth()
  const { pathname, search } = useLocation()
  if (loading) return <p className="status">Loading…</p>
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: pathname + search }} />
  return <Outlet />
}

export function OperatorRoute() {
  const { isOperator } = useAuth()
  return isOperator ? <Outlet /> : <NotFound />
}

export function AdminRoute() {
  const { isAdmin } = useAuth()
  return isAdmin ? <Outlet /> : <NotFound />
}

/** For /login: once signed in, users go to the page they came from, or to the dashboard. */
export function PublicOnlyRoute() {
  const { isAuthenticated, loading } = useAuth()
  const { state } = useLocation()
  if (loading) return <p className="status">Loading…</p>
  if (isAuthenticated) return <Navigate to={state?.from ?? '/'} replace />
  return <Outlet />
}
