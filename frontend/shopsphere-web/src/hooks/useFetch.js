import { useEffect, useState } from 'react'
import { errorMessage } from '../services/api.js'

/**
 * Loads data when a component appears, and again whenever one of the dependencies changes.
 *
 *   const { data, error, reload } = useFetch(() => getProduct(id), [id])
 *   if (!data) return <LoadingOrError error={error} />
 *
 * reload() loads again. setData() replaces the data without a request.
 */
export function useFetch(load, dependencies = []) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [reloadCount, setReloadCount] = useState(0)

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
        if (!outdated) {
          setData(null)
          setError(errorMessage(failure))
        }
      }
    }
    run()

    // React calls this before the next load. A slow old answer then no longer replaces a newer one.
    return () => {
      outdated = true
    }
  }, [...dependencies, reloadCount])

  function reload() {
    setReloadCount((count) => count + 1)
  }

  return { data, error, reload, setData }
}
