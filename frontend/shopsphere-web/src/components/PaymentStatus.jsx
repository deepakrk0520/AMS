/** The payment is missing while payment-service is not available. The rest of the order page still works. */
export default function PaymentStatus({ payment, refunding }) {
  if (refunding) return <span>The money is on its way back to you</span>
  if (!payment) return <span>Not available at the moment</span>

  return <span>{payment.status.replace('_', ' ')} ({payment.reference})</span>
}
