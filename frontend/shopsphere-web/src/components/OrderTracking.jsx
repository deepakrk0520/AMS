const STEPS = ['PAID', 'SHIPPED', 'DELIVERED']

/** Shows how far an order has come. */
export default function OrderTracking({ status }) {
  const current = STEPS.indexOf(status)
  if (current < 0) return null // cancelled, or not paid

  return (
    <ol className="tracking" aria-label="Order progress">
      {STEPS.map((step, index) => (
        <li key={step} className={index <= current ? 'done' : ''} aria-current={step === status ? 'step' : undefined}>
          {step}
        </li>
      ))}
    </ol>
  )
}
