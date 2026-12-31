import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

export default function Header({ unread }) {
  const { isAdmin, user, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const close = () => setOpen(false)

  return (
    <header className="header">
      <div className="header-inner">
        <Link to="/" className="brand" onClick={close}>AI AMS</Link>
        <button className="nav-toggle" aria-label="Toggle navigation" aria-expanded={open}
          onClick={() => setOpen(!open)}>
          ☰
        </button>
        <nav className={`nav${open ? ' open' : ''}`} aria-label="Main">
          <NavLink to="/" end onClick={close}>Dashboard</NavLink>
          <NavLink to="/incidents" onClick={close}>Incidents</NavLink>
          <NavLink to="/services" onClick={close}>Services</NavLink>
          <NavLink to="/approvals" onClick={close}>Approvals</NavLink>
          <NavLink to="/remediation" onClick={close}>Remediation</NavLink>
          {isAdmin && <NavLink to="/audit" onClick={close}>Audit log</NavLink>}
          {isAdmin && <NavLink to="/integrations" onClick={close}>Integrations</NavLink>}
          <NavLink to="/notifications" onClick={close}>
            Notifications {unread > 0 && <span className="count">{unread}</span>}
          </NavLink>
          <span className="muted">{user.name}</span>
          <button className="btn btn-secondary" onClick={logout}>Log out</button>
        </nav>
      </div>
    </header>
  )
}
