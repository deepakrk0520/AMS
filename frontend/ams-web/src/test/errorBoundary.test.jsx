import { render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import ErrorBoundary from '../components/ErrorBoundary.jsx'

function Broken() {
  throw new Error('bug')
}

it('shows a message when a page crashes', () => {
  vi.spyOn(console, 'error').mockImplementation(() => {}) // React reports the crash there
  render(<ErrorBoundary><Broken /></ErrorBoundary>)
  expect(screen.getByRole('alert')).toHaveTextContent('Something went wrong')
})
