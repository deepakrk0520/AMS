import { Suspense } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import ErrorBoundary from './ErrorBoundary.jsx'
import Header from './Header.jsx'

export default function Layout() {
  const { pathname } = useLocation()

  return (
    <>
      <Header />
      <main className="container">
        {/* The key gives every page a fresh boundary. Suspense waits for pages that are loaded on demand. */}
        <ErrorBoundary key={pathname}>
          <Suspense fallback={<p>Loading…</p>}>
            <Outlet />
          </Suspense>
        </ErrorBoundary>
      </main>
      <footer className="footer">© {new Date().getFullYear()} ShopSphere</footer>
    </>
  )
}
