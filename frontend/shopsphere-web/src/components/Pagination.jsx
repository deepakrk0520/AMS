import { useSearchParams } from 'react-router-dom'

/** Previous/next buttons. The page is kept in the URL (?page=1), so reload and "back" work. */
export default function Pagination({ page }) {
  const [params, setParams] = useSearchParams()
  if (page.totalPages <= 1) return null

  function goTo(number) {
    params.set('page', number)
    setParams(params)
  }

  // The backend counts pages from 0, people count from 1.
  return (
    <nav className="pagination" aria-label="Pages">
      <button className="btn btn-secondary" disabled={page.number === 0} onClick={() => goTo(page.number - 1)}>
        Previous
      </button>
      <span>Page {page.number + 1} of {page.totalPages}</span>
      <button className="btn btn-secondary" disabled={page.number + 1 >= page.totalPages}
        onClick={() => goTo(page.number + 1)}>
        Next
      </button>
    </nav>
  )
}
