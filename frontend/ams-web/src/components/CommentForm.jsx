import { useState } from 'react'
import { useAction } from '../hooks/useAction.js'
import { addComment } from '../services/incidentService.js'
import Alert from './Alert.jsx'
import TextArea from './TextArea.jsx'

export default function CommentForm({ incidentId, onAdded }) {
  const [sent, setSent] = useState(0)
  const send = useAction(async ({ text }) => {
    await addComment(incidentId, text)
    setSent(sent + 1)
    onAdded()
  })

  // A new key makes React start with a fresh, empty form.
  return (
    <form key={sent} onSubmit={send.submit}>
      <TextArea label="Comment" name="text" required />
      <Alert>{send.error}</Alert>
      <button className="btn" disabled={send.pending}>Add comment</button>
    </form>
  )
}
