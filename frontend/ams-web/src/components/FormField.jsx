import { useId } from 'react'

/** A label with its input. All other props, such as name or required, go to the input. */
export default function FormField({ label, ...inputProps }) {
  const id = useId()
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input id={id} {...inputProps} />
    </div>
  )
}
