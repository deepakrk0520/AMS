import { Link } from 'react-router-dom'
import { formatMoney } from '../utils/format.js'

export default function OrderSummary({ cart }) {
  return (
    <section className="panel">
      <h2>Your order</h2>
      <ul className="rows">
        {cart.items.map((item) => (
          <li key={item.productId}>
            <span className="grow">{item.quantity} × {item.name}</span>
            <span>{formatMoney(item.lineTotal)}</span>
          </li>
        ))}
      </ul>
      <p className="total">Total <strong>{formatMoney(cart.total)}</strong></p>
      <Link to="/cart">Change cart</Link>
    </section>
  )
}
