import { Link } from 'react-router-dom'
import { formatMoney } from '../utils/format.js'
import ProductImage from './ProductImage.jsx'

export default function ProductCard({ product }) {
  return (
    <li className="product-card">
      <Link to={`/products/${product.id}`}>
        <ProductImage product={product} />
        <span className="muted">{product.category.name}</span>
        <strong>{product.name}</strong>
        <span>{formatMoney(product.price)}</span>
        {!product.inStock && <span className="muted">Out of stock</span>}
      </Link>
    </li>
  )
}
