import { useAction } from '../../hooks/useAction.js'
import { useFetch } from '../../hooks/useFetch.js'
import { saveProduct } from '../../services/adminService.js'
import { listCategories } from '../../services/catalogService.js'
import Alert from '../Alert.jsx'
import FormField from '../FormField.jsx'
import LoadingOrError from '../LoadingOrError.jsx'
import SelectField from '../SelectField.jsx'

/** Creates a product, or edits the given one if it already has an id. */
export default function ProductForm({ product, onSaved, onCancel }) {
  const { data: categories, error } = useFetch(listCategories)
  const save = useAction(async (values) => {
    await saveProduct(product.id, values)
    onSaved()
  })

  if (!categories) return <LoadingOrError error={error} />

  return (
    <form className="panel" onSubmit={save.submit}>
      <h2>{product.id ? `Edit ${product.name}` : 'New product'}</h2>
      <Alert>{save.error}</Alert>
      <div className="field-row">
        <FormField label="SKU" name="sku" defaultValue={product.sku} maxLength={50} required />
        <FormField label="Name" name="name" defaultValue={product.name} maxLength={200} required />
      </div>
      <div className="field-row">
        <FormField label="Price" name="price" type="number" min="0.01" step="0.01" defaultValue={product.price} required />
        <SelectField label="Category" name="categoryId" defaultValue={product.category?.id} required>
          <option value="">Choose a category</option>
          {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
        </SelectField>
      </div>
      <FormField label="Description" name="description" defaultValue={product.description} maxLength={2000} />
      <div className="actions">
        <button className="btn" disabled={save.pending}>Save product</button>
        <button type="button" className="btn btn-secondary" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  )
}
