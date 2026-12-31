import { Component } from 'react'

/**
 * Shows a message instead of a blank page when a component crashes. React offers this only for
 * classes, so this is the one class component in the app.
 */
export default class ErrorBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <section className="panel" role="alert">
        <h1>Something went wrong</h1>
        <p>This page has a problem. Please reload it, or choose another page above.</p>
        <button className="btn" onClick={() => window.location.reload()}>Reload</button>
      </section>
    )
  }
}
