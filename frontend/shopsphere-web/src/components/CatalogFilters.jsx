import { useSearchParams } from 'react-router-dom'
import { useFetch } from '../hooks/useFetch.js'
import { listCategories } from '../services/catalogService.js'
import FormField from './FormField.jsx'
import SelectField from './SelectField.jsx'

/** Search, category and sorting. Each change goes into the URL, and the catalogue follows the URL. */
export default function CatalogFilters() {
  const [params, setParams] = useSearchParams()
  const { data: categories } = useFetch(listCategories)

  function setFilter(name, value) {
    if (value) params.set(name, value)
    else params.delete(name)
    params.delete('page') // a new filter starts at the first page
    setParams(params)
  }

  function handleSearch(event) {
    event.preventDefault()
    setFilter('search', new FormData(event.currentTarget).get('search'))
  }

  return (
    <form className="filters" role="search" onSubmit={handleSearch}>
      {/* The key refills the input when the browser's back button changes the URL. */}
      <FormField key={params.get('search')} label="Search" name="search" type="search" placeholder="Name or SKU"
        defaultValue={params.get('search')} />
      <SelectField label="Category" value={params.get('categoryId') ?? ''}
        onChange={(event) => setFilter('categoryId', event.target.value)}>
        <option value="">All categories</option>
        {categories?.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
      </SelectField>
      <SelectField label="Sort by" value={params.get('sort') ?? ''}
        onChange={(event) => setFilter('sort', event.target.value)}>
        <option value="">Name</option>
        <option value="price,asc">Price: low to high</option>
        <option value="price,desc">Price: high to low</option>
      </SelectField>
      <button className="btn">Search</button>
    </form>
  )
}
