import { useSearchParams } from 'react-router-dom'
import CatalogFilters from '../components/CatalogFilters.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import Pagination from '../components/Pagination.jsx'
import ProductCard from '../components/ProductCard.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { searchProducts } from '../services/catalogService.js'

/** The start page. The URL holds the search, for example /?search=lamp&sort=price,asc&page=1 */
export default function Catalog() {
  const [params] = useSearchParams()

  return (
    <>
      <title>ShopSphere</title>
      <h1>Shop</h1>
      <CatalogFilters />
      <ProductList query={params.toString()} />
    </>
  )
}

function ProductList({ query }) {
  const { data: products, error } = useFetch(() => searchProducts(query), [query])
  if (!products) return <LoadingOrError error={error} />

  return (
    <>
      <p className="muted" role="status">{products.page.totalElements} products</p>
      <ul className="product-grid">
        {products.content.map((product) => <ProductCard key={product.id} product={product} />)}
      </ul>
      <Pagination page={products.page} />
    </>
  )
}
