import Alert from '../components/Alert.jsx'
import FormField from '../components/FormField.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'

export default function Login() {
  const { login } = useAuth()
  // Signing in makes PublicOnlyRoute leave this page, so there is nothing to do afterwards.
  const signIn = useAction(login)

  return (
    <main className="container">
      <title>Log in | AI AMS</title>
      <section className="card">
        <h1>Log in to AI AMS</h1>
        <Alert>{signIn.error}</Alert>
        <form onSubmit={signIn.submit}>
          <FormField label="Email" name="email" type="email" autoComplete="email" required />
          <FormField label="Password" name="password" type="password" autoComplete="current-password" required />
          <button className="btn btn-block" disabled={signIn.pending}>Log in</button>
        </form>
        <p className="muted">No account? An AMS administrator can create one for you.</p>
      </section>
    </main>
  )
}
