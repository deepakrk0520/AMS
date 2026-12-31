import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useCart } from '../context/CartContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { checkout } from '../services/orderService.js'
import { formatMoney } from '../utils/format.js'
import AddressText from './AddressText.jsx'
import Alert from './Alert.jsx'

/** Choose an address and a test card, then pay. */
export default function PaymentForm({ addresses, total }) {
  const { reload: reloadCart } = useCart()
  const navigate = useNavigate()
  // One key for this purchase. Paying again after an error can then never create a second order.
  const [idempotencyKey] = useState(() => crypto.randomUUID())
  const pay = useAction(async (values) => {
    const order = await checkout(values, idempotencyKey)
    navigate(`/orders/${order.id}`, { replace: true, state: { placed: true } })
    reloadCart() // the backend has emptied it
  })

  return (
    <form className="panel" onSubmit={pay.submit}>
      <fieldset>
        <legend>Delivery address</legend>
        {addresses.map(({ id, address }) => (
          <label key={id} className="choice">
            <input type="radio" name="addressId" value={id} defaultChecked={id === addresses[0].id} />
            <AddressText address={address} />
          </label>
        ))}
        <Link to="/account">Manage addresses</Link>
      </fieldset>

      {/* The backend simulates payments. Each token has a fixed outcome (P2-T07). */}
      <fieldset>
        <legend>Payment (simulated, no money moves)</legend>
        <label className="choice">
          <input type="radio" name="paymentToken" value="tok_visa" defaultChecked /> Test card: payment succeeds
        </label>
        <label className="choice">
          <input type="radio" name="paymentToken" value="tok_declined" /> Test card: declined
        </label>
        <label className="choice">
          <input type="radio" name="paymentToken" value="tok_insufficient_funds" /> Test card: insufficient funds
        </label>
      </fieldset>

      <Alert>{pay.error}</Alert>
      <button className="btn" disabled={pay.pending}>Pay {formatMoney(total)}</button>
    </form>
  )
}
