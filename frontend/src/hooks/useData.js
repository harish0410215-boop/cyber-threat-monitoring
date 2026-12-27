import { useCallback, useEffect, useState } from 'react'
import { api } from '../services/api.js'

export function expired(err) {
  if (err.status !== 401) return
  sessionStorage.removeItem('token')
  window.location.reload()
}

export default function useData(path, seconds = 0) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const load = useCallback(() =>
    api(path)
      .then((d) => { setData(d); setError('') })
      .catch((err) => { expired(err); setError(err.message) }), [path])

  useEffect(() => {
    load()
    if (!seconds) return
    const timer = setInterval(load, seconds * 1000)
    return () => clearInterval(timer)
  }, [load, seconds])

  return { data, error, load }
}
