import { NavLink, Outlet } from 'react-router-dom'

export default function AdminLayout() {
  return (
    <>
      <title>Admin | ShopSphere</title>
      <nav className="tabs" aria-label="Admin">
        <NavLink to="/admin/products">Products</NavLink>
        <NavLink to="/admin/categories">Categories</NavLink>
        <NavLink to="/admin/inventory">Inventory</NavLink>
      </nav>
      <Outlet />
    </>
  )
}
