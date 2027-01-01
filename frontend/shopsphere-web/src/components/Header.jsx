import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useCart } from '../context/CartContext.jsx'

export default function Header() {
  const { isAuthenticated, isAdmin, login, signUp, logout } = useAuth()
  const { cart } = useCart()
  const [open, setOpen] = useState(false)
  const itemCount = cart ? cart.items.reduce((sum, item) => sum + item.quantity, 0) : 0
  const close = () => setOpen(false)

  return (
    <header className="header">
      <div className="header-inner">
        <Link to="/" className="brand" onClick={close}>
          <span className="brand-mark" aria-hidden="true">◎</span> ShopSphere
        </Link>
        <button
          className="nav-toggle"
          aria-label="Toggle navigation"
          aria-expanded={open}
          onClick={() => setOpen((o) => !o)}
        >
          ☰
        </button>
        <nav className={`nav${open ? ' open' : ''}`} aria-label="Main">
          <NavLink to="/" end onClick={close}>Shop</NavLink>
          {isAuthenticated ? (
            <>
              <NavLink to="/cart" onClick={close}>Cart ({itemCount})</NavLink>
              <NavLink to="/orders" onClick={close}>Orders</NavLink>
              {isAdmin && <NavLink to="/admin/products" onClick={close}>Admin</NavLink>}
              <NavLink to="/account" onClick={close}>Account</NavLink>
              <button className="btn btn-secondary" onClick={logout}>Log out</button>
            </>
          ) : (
            <>
              <button className="btn btn-secondary" onClick={login}>Log in</button>
              <button className="btn" onClick={signUp}>Sign up</button>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
