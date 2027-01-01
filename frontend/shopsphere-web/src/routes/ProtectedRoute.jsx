import { Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import Login from '../pages/Login.jsx'
import NotFound from '../pages/NotFound.jsx'

/** Requires a signed-in user, and asks everybody else to log in. */
export function ProtectedRoute() {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return <p className="status">Loading…</p>
  return isAuthenticated ? <Outlet /> : <Login />
}

/** Hides admin pages from customers. The backend enforces the role on every admin request. */
export function AdminRoute() {
  const { isAdmin } = useAuth()
  return isAdmin ? <Outlet /> : <NotFound />
}
