import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import { useCart } from '../context/CartContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { getAvailability } from '../services/catalogService.js'
import Alert from './Alert.jsx'
import FormField from './FormField.jsx'
import LoadingOrError from './LoadingOrError.jsx'
import SuccessMessage from './SuccessMessage.jsx'

/** Shows the stock, and a quantity form for signed-in customers. */
export default function AddToCart({ productId }) {
  const { isAuthenticated } = useAuth()
  const { addItem } = useCart()
  const { pathname } = useLocation()
  const { data: stock, error } = useFetch(() => getAvailability(productId), [productId])
  const [added, setAdded] = useState(false)
  const add = useAction(async ({ quantity }) => {
    setAdded(false)
    await addItem(productId, Number(quantity))
    setAdded(true)
  })

  if (!stock) return <LoadingOrError error={error} />
  if (!stock.inStock) return <p className="badge badge-danger">Out of stock</p>

  return (
    <>
      <p className="badge">{stock.quantity} in stock</p>
      {!isAuthenticated && <p><Link to="/login" state={{ from: pathname }} className="btn">Log in to buy</Link></p>}
      {isAuthenticated && (
        <form onSubmit={add.submit}>
          <Alert>{add.error}</Alert>
          {added && <SuccessMessage>Added to your cart. <Link to="/cart">View cart</Link></SuccessMessage>}
          <FormField label="Quantity" name="quantity" type="number" min={1} max={Math.min(stock.quantity, 99)}
            defaultValue={1} required />
          <button className="btn" disabled={add.pending}>Add to cart</button>
        </form>
      )}
    </>
  )
}
