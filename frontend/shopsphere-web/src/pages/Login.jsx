import { Link, useLocation } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import FormField from '../components/FormField.jsx'
import SuccessMessage from '../components/SuccessMessage.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'

export default function Login() {
  const { login } = useAuth()
  const { state } = useLocation()
  // Signing in makes PublicOnlyRoute leave this page, so there is nothing to do afterwards.
  const signIn = useAction(login)

  return (
    <section className="card">
      <title>Log in | ShopSphere</title>
      <h1>Log in</h1>
      {state?.registered && <SuccessMessage>Account created. Please log in.</SuccessMessage>}
      <Alert>{signIn.error}</Alert>
      <form onSubmit={signIn.submit}>
        <FormField label="Email" name="email" type="email" autoComplete="email" required />
        <FormField label="Password" name="password" type="password" autoComplete="current-password" required />
        <button className="btn btn-block" disabled={signIn.pending}>Log in</button>
      </form>
      <p className="muted">No account? <Link to="/register" state={state}>Sign up</Link></p>
    </section>
  )
}
