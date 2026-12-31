import Alert from './Alert.jsx'

/** What a page shows while its data is not there: the error if there is one, else "Loading…". */
export default function LoadingOrError({ error }) {
  if (error) return <Alert>{error}</Alert>
  return <p className="status">Loading…</p>
}
