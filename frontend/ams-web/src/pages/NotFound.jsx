import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <section className="card">
      <title>Page not found | AI AMS</title>
      <h1>Page not found</h1>
      <Link to="/">Go to the dashboard</Link>
    </section>
  )
}
