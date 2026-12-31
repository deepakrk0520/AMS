import { useFetch } from '../hooks/useFetch.js'
import { getPayment } from '../services/orderService.js'
import LoadingOrError from './LoadingOrError.jsx'

export default function PaymentStatus({ orderId }) {
  const { data: payment, error } = useFetch(() => getPayment(orderId), [orderId])
  if (!payment) return <LoadingOrError error={error} />

  return <span>{payment.status.replace('_', ' ')} ({payment.reference})</span>
}
