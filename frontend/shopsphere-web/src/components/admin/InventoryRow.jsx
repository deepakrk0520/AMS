import { useAction } from '../../hooks/useAction.js'
import { adjustStock, setReorderLevel } from '../../services/adminService.js'
import Alert from '../Alert.jsx'

export default function InventoryRow({ row, onChanged }) {
  const adjust = useAction(async ({ change }) => {
    await adjustStock(row.productId, Number(change))
    onChanged()
  })
  const reorder = useAction(async ({ reorderLevel }) => {
    await setReorderLevel(row.productId, Number(reorderLevel))
    onChanged()
  })

  return (
    <tr>
      <td>{row.sku}</td>
      <td>{row.productName}</td>
      <td>{row.quantity} {row.lowStock && <span className="badge badge-danger">Low</span>}</td>
      <td>
        {/* The key changes with the stock, which gives an empty input again. */}
        <form className="inline-form" key={row.quantity} onSubmit={adjust.submit}>
          <input name="change" type="number" placeholder="10 or -2" aria-label={`Stock change for ${row.productName}`}
            min={-100000} max={100000} required />
          <button className="btn btn-secondary" disabled={adjust.pending}>Apply</button>
        </form>
        <Alert>{adjust.error}</Alert>
      </td>
      <td>
        <form className="inline-form" onSubmit={reorder.submit}>
          <input name="reorderLevel" type="number" min={0} defaultValue={row.reorderLevel}
            aria-label={`Reorder level for ${row.productName}`} required />
          <button className="btn btn-secondary" disabled={reorder.pending}>Save</button>
        </form>
        <Alert>{reorder.error}</Alert>
      </td>
    </tr>
  )
}
