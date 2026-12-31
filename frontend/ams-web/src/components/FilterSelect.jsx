import { useSearchParams } from 'react-router-dom'
import { formatWord } from '../utils/format.js'
import SelectField from './SelectField.jsx'

/** A drop-down that keeps its choice in the URL, for example ?status=OPEN. */
export default function FilterSelect({ label, name, options }) {
  const [params, setParams] = useSearchParams()

  function choose(event) {
    params.set(name, event.target.value)
    params.delete('page')
    setParams(params)
  }

  return (
    <SelectField label={label} value={params.get(name) ?? ''} onChange={choose}>
      <option value="">All</option>
      {options.map((option) => <option key={option} value={option}>{formatWord(option)}</option>)}
    </SelectField>
  )
}
