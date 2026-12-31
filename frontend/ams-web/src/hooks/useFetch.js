import { useEffect, useState } from 'react'
import { errorMessage } from '../services/api.js'

/**
 * Loads data when a component appears, and again whenever one of the dependencies changes.
 *
 *   const { data, error, reload } = useFetch(() => getService(id), [id])
 *   if (!data) return <LoadingOrError error={error} />
 *
 * reload() loads again. { refreshSeconds: 30 } also does so by itself every 30 seconds.
 * If loading again fails, the old data stays and "error" is set, so show <Alert>{error}</Alert> too.
 */
export function useFetch(load, dependencies = [], { refreshSeconds } = {}) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [reloadCount, setReloadCount] = useState(0)

  function reload() {
    setReloadCount((count) => count + 1)
  }

  useEffect(() => {
    let outdated = false

    async function run() {
      try {
        const result = await load()
        if (!outdated) {
          setData(result)
          setError('')
        }
      } catch (failure) {
        if (!outdated) setError(errorMessage(failure))
      }
    }
    run()

    // React calls this before the next load. A slow old answer then no longer replaces a newer one.
    return () => {
      outdated = true
    }
  }, [...dependencies, reloadCount])

  useEffect(() => {
    if (!refreshSeconds) return
    const timer = setInterval(reload, refreshSeconds * 1000)
    return () => clearInterval(timer)
  }, [refreshSeconds])

  return { data, error, reload }
}
