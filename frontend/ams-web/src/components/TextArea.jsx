import { useId } from 'react'

/** A label with a larger text input. */
export default function TextArea({ label, ...textareaProps }) {
  const id = useId()
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <textarea id={id} rows={3} maxLength={5000} {...textareaProps} />
    </div>
  )
}
