import { Link, useParams } from 'react-router-dom'
import AddToCart from '../components/AddToCart.jsx'
import LoadingOrError from '../components/LoadingOrError.jsx'
import ProductImage from '../components/ProductImage.jsx'
import { useFetch } from '../hooks/useFetch.js'
import { getProduct } from '../services/catalogService.js'
import { formatMoney } from '../utils/format.js'

export default function ProductDetails() {
  const { id } = useParams()
  const { data: product, error } = useFetch(() => getProduct(id), [id])
  if (!product) return <LoadingOrError error={error} />

  return (
    <>
      <title>{`${product.name} | ShopSphere`}</title>
      <p><Link to="/">← Back to the shop</Link></p>
      <article className="product-details">
        <ProductImage product={product} />
        <div>
          <span className="muted">{product.category.name}</span>
          <h1>{product.name}</h1>
          <p className="price">{formatMoney(product.price)}</p>
          <p>{product.description}</p>
          <p className="muted">SKU {product.sku}</p>
          <AddToCart productId={product.id} />
        </div>
      </article>
    </>
  )
}
