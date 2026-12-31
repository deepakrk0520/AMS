import { useSearchParams } from 'react-router-dom'
import LoadingOrError from '../../components/LoadingOrError.jsx'
import Pagination from '../../components/Pagination.jsx'
import InventoryRow from '../../components/admin/InventoryRow.jsx'
import { useFetch } from '../../hooks/useFetch.js'
import { listInventory } from '../../services/adminService.js'

export default function AdminInventory() {
  const [params, setParams] = useSearchParams()
  const page = params.get('page')
  const lowStock = params.get('lowStock') === 'true'
  const { data: inventory, error, reload } = useFetch(() => listInventory(lowStock, page), [lowStock, page])
  if (!inventory) return <LoadingOrError error={error} />

  return (
    <>
      <h1>Inventory</h1>
      <label className="choice">
        <input type="checkbox" checked={lowStock} onChange={() => setParams({ lowStock: !lowStock })} />
        Only low stock
      </label>
      <section className="panel">
        <table>
          <thead>
            <tr><th>SKU</th><th>Product</th><th>In stock</th><th>Change stock</th><th>Reorder level</th></tr>
          </thead>
          <tbody>
            {inventory.content.map((row) => <InventoryRow key={row.productId} row={row} onChanged={reload} />)}
          </tbody>
        </table>
        <Pagination page={inventory.page} />
      </section>
    </>
  )
}
