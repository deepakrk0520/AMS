import { Link } from 'react-router-dom'
import CartLine from '../components/CartLine.jsx'
import EmptyCart from '../components/EmptyCart.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import { useCart } from '../context/CartContext.jsx'
import { formatMoney } from '../utils/format.js'

export default function Cart() {
  const { cart, error } = useCart()
  if (!cart) return <LoadingOrError error={error} />
  if (cart.items.length === 0) return <EmptyCart />

  const allAvailable = cart.items.every((item) => item.available)
  return (
    <>
      <title>Cart | ShopSphere</title>
      <h1>Your cart</h1>
      <section className="panel">
        <ul className="rows">
          {cart.items.map((item) => <CartLine key={item.productId} item={item} />)}
        </ul>
        <p className="total">Total <strong>{formatMoney(cart.total)}</strong></p>
        {allAvailable && <Link to="/checkout" className="btn">Go to checkout</Link>}
        {!allAvailable && <p className="alert alert-error">Remove the unavailable products to continue.</p>}
      </section>
    </>
  )
}
