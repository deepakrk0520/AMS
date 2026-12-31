import { Link, useLocation, useParams } from 'react-router-dom'
import AddressText from '../components/AddressText.jsx'
import Alert from '../components/Alert.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import OrderTracking from '../components/OrderTracking.jsx'
import PaymentStatus from '../components/PaymentStatus.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import SuccessMessage from '../components/SuccessMessage.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { cancelOrder, getOrder } from '../services/orderService.js'
import { formatDate, formatMoney } from '../utils/format.js'

export default function OrderDetails() {
  const { id } = useParams()
  const { state } = useLocation() // { placed: true } when coming from checkout
  const { data: order, error, setData: setOrder } = useFetch(() => getOrder(id), [id])
  const cancel = useAction(async () => setOrder(await cancelOrder(id)))
  if (!order) return <LoadingOrError error={error} />

  const paid = !['PENDING', 'PAYMENT_FAILED'].includes(order.status)

  return (
    <>
      <title>Order | ShopSphere</title>
      <p><Link to="/orders">← All orders</Link></p>
      <h1>Order <StatusBadge status={order.status} /></h1>
      {state?.placed && order.status === 'PAID' && (
        <SuccessMessage>Thank you! Your order has been placed.</SuccessMessage>
      )}
      <OrderTracking status={order.status} />

      <section className="panel">
        <ul className="rows">
          {order.items.map((item) => (
            <li key={item.productId}>
              <span className="grow">{item.quantity} × {item.productName}</span>
              <span>{formatMoney(item.unitPrice * item.quantity)}</span>
            </li>
          ))}
        </ul>
        <p className="total">Total <strong>{formatMoney(order.total)}</strong></p>
        <dl className="profile">
          <dt>Order number</dt><dd>{order.id}</dd>
          <dt>Placed</dt><dd>{formatDate(order.createdAt)}</dd>
          <dt>Delivery to</dt><dd><AddressText address={order.shippingAddress} /></dd>
          {/* The key loads the payment again when a cancellation changed it. */}
          <dt>Payment</dt>
          <dd>{paid ? <PaymentStatus key={order.status} orderId={id} /> : 'Nothing was charged'}</dd>
        </dl>
      </section>

      <Alert>{cancel.error}</Alert>
      {order.status === 'PAID' && (
        <button className="btn btn-secondary" disabled={cancel.pending} onClick={() => cancel.run()}>
          Cancel order
        </button>
      )}
    </>
  )
}
