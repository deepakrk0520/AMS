import { Link } from 'react-router-dom'

export default function EmptyCart() {
  return (
    <>
      <h1>Your cart is empty</h1>
      <Link to="/" className="btn">Go shopping</Link>
    </>
  )
}
