import { Link } from 'react-router-dom'
import { useCart } from '../context/CartContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { formatMoney } from '../utils/format.js'
import Alert from './Alert.jsx'

export default function CartLine({ item }) {
  const { setQuantity, removeItem } = useCart()
  const change = useAction((quantity) => setQuantity(item.productId, quantity))
  const remove = useAction(() => removeItem(item.productId))

  return (
    <li>
      <div className="grow">
        <Link to={`/products/${item.productId}`}>{item.name}</Link>
        <span className="muted"> {formatMoney(item.unitPrice)} each</span>
        {!item.available && <span className="badge badge-danger">No longer available</span>}
        <Alert>{change.error || remove.error}</Alert>
      </div>
      <div className="stepper">
        <button aria-label={`One less ${item.name}`} disabled={change.pending || item.quantity === 1}
          onClick={() => change.run(item.quantity - 1)}>−</button>
        <output aria-label={`Quantity of ${item.name}`}>{item.quantity}</output>
        <button aria-label={`One more ${item.name}`} disabled={change.pending || item.quantity === 99}
          onClick={() => change.run(item.quantity + 1)}>+</button>
      </div>
      <span>{formatMoney(item.lineTotal)}</span>
      <button className="btn btn-secondary" aria-label={`Remove ${item.name}`} disabled={remove.pending}
        onClick={() => remove.run()}>Remove</button>
    </li>
  )
}
