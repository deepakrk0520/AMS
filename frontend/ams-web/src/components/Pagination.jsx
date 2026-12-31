import { useSearchParams } from 'react-router-dom'
import { PAGE_SIZE } from '../services/api.js'

/** Previous/next buttons. The page is kept in the URL (?page=2), so reload and "back" work. */
export default function Pagination({ total }) {
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page') ?? 1)
  const pages = Math.ceil(total / PAGE_SIZE)
  if (pages <= 1) return null

  function goTo(number) {
    params.set('page', number)
    setParams(params)
  }

  return (
    <nav className="pagination" aria-label="Pages">
      <button className="btn btn-secondary" disabled={page === 1} onClick={() => goTo(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button className="btn btn-secondary" disabled={page === pages} onClick={() => goTo(page + 1)}>Next</button>
    </nav>
  )
}
