import { Link, useLocation, useNavigate } from 'react-router-dom'
import Alert from '../components/Alert.jsx'
import FormField from '../components/FormField.jsx'
import { useAction } from '../hooks/useAction.js'
import { register } from '../services/authService.js'

export default function Register() {
  const navigate = useNavigate()
  const { state } = useLocation()
  const signUp = useAction(async (values) => {
    await register(values)
    navigate('/login', { replace: true, state: { ...state, registered: true } })
  })

  return (
    <section className="card">
      <title>Sign up | ShopSphere</title>
      <h1>Create your account</h1>
      <Alert>{signUp.error}</Alert>
      <form onSubmit={signUp.submit}>
        <FormField label="First name" name="firstName" autoComplete="given-name" maxLength={100} required />
        <FormField label="Last name" name="lastName" autoComplete="family-name" maxLength={100} required />
        <FormField label="Email" name="email" type="email" autoComplete="email" required />
        <FormField label="Password (at least 8 characters)" name="password" type="password"
          autoComplete="new-password" minLength={8} maxLength={72} required />
        <button className="btn btn-block" disabled={signUp.pending}>Sign up</button>
      </form>
      <p className="muted">Already registered? <Link to="/login" state={state}>Log in</Link></p>
    </section>
  )
}
