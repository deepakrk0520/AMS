/** Placeholder with the first letter of the product: the backend stores no images. */
export default function ProductImage({ product }) {
  return <span className="product-image" aria-hidden="true">{product.name[0]}</span>
}
