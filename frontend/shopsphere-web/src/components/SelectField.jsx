import { useId } from 'react'

/** A label with its drop-down list. Pass the <option> elements as children. */
export default function SelectField({ label, children, ...selectProps }) {
  const id = useId()
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <select id={id} {...selectProps}>{children}</select>
    </div>
  )
}
