import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import LoadingOrError from '../../components/LoadingOrError.jsx'
import Pagination from '../../components/Pagination.jsx'
import ProductForm from '../../components/admin/ProductForm.jsx'
import ProductRow from '../../components/admin/ProductRow.jsx'
import { useFetch } from '../../hooks/useFetch.js'
import { listProducts } from '../../services/adminService.js'

const NEW_PRODUCT = {}

export default function AdminProducts() {
  const [params] = useSearchParams()
  const page = params.get('page')
  const { data: products, error, reload } = useFetch(() => listProducts(page), [page])
  const [editing, setEditing] = useState(null) // the product shown in the form, or null for no form

  function handleSaved() {
    setEditing(null)
    reload()
  }

  if (!products) return <LoadingOrError error={error} />

  return (
    <>
      <h1>Products</h1>
      <button className="btn" onClick={() => setEditing(NEW_PRODUCT)}>New product</button>
      {/* The key gives each product its own, freshly filled form. */}
      {editing && (
        <ProductForm key={editing.id} product={editing} onSaved={handleSaved} onCancel={() => setEditing(null)} />
      )}
      <section className="panel">
        <table>
          <thead>
            <tr><th>SKU</th><th>Name</th><th>Category</th><th>Price</th><th>Status</th><th>Actions</th></tr>
          </thead>
          <tbody>
            {products.content.map((product) => (
              <ProductRow key={product.id} product={product} onEdit={() => setEditing(product)} onChanged={reload} />
            ))}
          </tbody>
        </table>
        <Pagination page={products.page} />
      </section>
    </>
  )
}
