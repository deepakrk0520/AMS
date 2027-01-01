import Alert from '../components/Alert.jsx'
import { useAuth } from '../context/AuthContext.jsx'

/** Shown instead of a page that needs a login. */
export default function Login() {
  const { login, signUp, error } = useAuth()

  return (
    <section className="card">
      <title>Log in | ShopSphere</title>
      <h1>Please log in</h1>
      {error && <Alert>The login did not work. Please try again.</Alert>}
      <p className="muted">You need an account for this page. Afterwards you come back here.</p>
      <button className="btn btn-block" onClick={login}>Log in</button>
      <p className="muted">No account? <button className="btn btn-secondary" onClick={signUp}>Sign up</button></p>
    </section>
  )
}
