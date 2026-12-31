import AddressForm from '../components/AddressForm.jsx'
import EmptyCart from '../components/EmptyCart.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import OrderSummary from '../components/OrderSummary.jsx'
import PaymentForm from '../components/PaymentForm.jsx'
import { useCart } from '../context/CartContext.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { listAddresses } from '../services/customerService.js'

export default function Checkout() {
  const { cart, error: cartError } = useCart()
  const { data: addresses, error: addressError, reload } = useFetch(listAddresses)
  if (!cart || !addresses) return <LoadingOrError error={cartError || addressError} />
  if (cart.items.length === 0) return <EmptyCart />

  return (
    <>
      <title>Checkout | ShopSphere</title>
      <h1>Checkout</h1>
      <OrderSummary cart={cart} />
      {addresses.length === 0 && (
        <section className="panel">
          <h2>Where should we send it?</h2>
          <AddressForm onSaved={reload} />
        </section>
      )}
      {addresses.length > 0 && <PaymentForm addresses={addresses} total={cart.total} />}
    </>
  )
}
