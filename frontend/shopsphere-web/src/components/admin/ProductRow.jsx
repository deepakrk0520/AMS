import { useAction } from '../../hooks/useAction.js'
import { setProductActive } from '../../services/adminService.js'
import { formatMoney } from '../../utils/format.js'
import Alert from '../Alert.jsx'

export default function ProductRow({ product, onEdit, onChanged }) {
  const toggleLabel = product.active ? 'Hide' : 'Show'
  const toggle = useAction(async () => {
    await setProductActive(product.id, !product.active)
    onChanged()
  })

  return (
    <tr>
      <td>{product.sku}</td>
      <td>{product.name}</td>
      <td>{product.category.name}</td>
      <td>{formatMoney(product.price)}</td>
      <td>{product.active ? 'Active' : 'Hidden'}</td>
      <td>
        <div className="actions">
          <button className="btn btn-secondary" aria-label={`Edit ${product.name}`} onClick={onEdit}>Edit</button>
          <button className="btn btn-secondary" aria-label={`${toggleLabel} ${product.name}`}
            disabled={toggle.pending} onClick={() => toggle.run()}>{toggleLabel}</button>
        </div>
        <Alert>{toggle.error}</Alert>
      </td>
    </tr>
  )
}
