import { Link, useSearchParams } from 'react-router-dom'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { listOrders } from '../services/orderService.js'
import { formatDate, formatMoney } from '../utils/format.js'

export default function Orders() {
  const [params] = useSearchParams()
  const page = params.get('page')
  const { data: orders, error } = useFetch(() => listOrders(page), [page])
  if (!orders) return <LoadingOrError error={error} />

  return (
    <>
      <title>Orders | ShopSphere</title>
      <h1>Your orders</h1>
      {orders.content.length === 0 && <p>You have no orders yet. <Link to="/">Go shopping</Link></p>}
      <ul className="rows">
        {orders.content.map((order) => (
          <li key={order.id}>
            <div className="grow">
              <Link to={`/orders/${order.id}`}>{order.items.map((item) => item.productName).join(', ')}</Link>
              <div className="muted">{formatDate(order.createdAt)}</div>
            </div>
            <StatusBadge status={order.status} />
            <span>{formatMoney(order.total)}</span>
          </li>
        ))}
      </ul>
      <Pagination page={orders.page} />
    </>
  )
}
