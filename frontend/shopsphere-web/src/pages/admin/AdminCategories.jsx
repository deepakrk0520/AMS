import Alert from '../../components/Alert.jsx'
import FormField from '../../components/FormField.jsx'
import LoadingOrError from '../../components/LoadingOrError.jsx'
import { useAction } from '../../hooks/useAction.js'
import { useFetch } from '../../hooks/useFetch.js'
import { createCategory, deleteCategory } from '../../services/adminService.js'
import { listCategories } from '../../services/catalogService.js'

export default function AdminCategories() {
  const { data: categories, error, reload } = useFetch(listCategories)
  const create = useAction(async (values) => {
    await createCategory(values)
    reload()
  })
  const remove = useAction(async (id) => {
    await deleteCategory(id)
    reload()
  })

  if (!categories) return <LoadingOrError error={error} />

  return (
    <>
      <h1>Categories</h1>
      {/* The key changes with each new category, which gives an empty form again. */}
      <form className="panel" key={categories.length} onSubmit={create.submit}>
        <Alert>{create.error}</Alert>
        <div className="field-row">
          <FormField label="Name" name="name" maxLength={100} required />
          <FormField label="Description" name="description" maxLength={500} />
        </div>
        <button className="btn" disabled={create.pending}>Add category</button>
      </form>
      <section className="panel">
        <Alert>{remove.error}</Alert>
        <ul className="rows">
          {categories.map((category) => (
            <li key={category.id}>
              <span className="grow">{category.name} <span className="muted">{category.description}</span></span>
              <button className="btn btn-secondary" aria-label={`Delete ${category.name}`} disabled={remove.pending}
                onClick={() => remove.run(category.id)}>Delete</button>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
