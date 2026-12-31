import { useState } from 'react'
import { errorMessage } from '../services/api.js'

/**
 * Runs something the user started, such as saving a form, and tracks its progress and error.
 *
 *   const save = useAction((values) => updateProfile(values))
 *
 *   <form onSubmit={save.submit}>                      passes the form fields as one object
 *   <button onClick={() => save.run(id)}>              passes whatever you give it
 *   <button disabled={save.pending}>  <Alert>{save.error}</Alert>
 */
export function useAction(action) {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  async function run(value) {
    setPending(true)
    setError('')
    try {
      await action(value)
    } catch (failure) {
      setError(errorMessage(failure))
    }
    setPending(false)
  }

  function submit(event) {
    event.preventDefault() // stops the browser from reloading the page
    // The second value adds the name and value of the button that was clicked.
    const fields = new FormData(event.currentTarget, event.nativeEvent.submitter)
    run(Object.fromEntries(fields))
  }

  return { run, submit, pending, error }
}
