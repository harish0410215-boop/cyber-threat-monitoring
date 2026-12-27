import { useEffect, useState } from 'react'
import Shell from './components/Shell.jsx'
import Login from './pages/Login.jsx'
import { api } from './services/api.js'

export default function App() {
  const [user, setUser] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!sessionStorage.getItem('token')) return
    api('/auth/me')
      .then((d) => setUser(d.username))
      .catch(() => sessionStorage.removeItem('token'))
  }, [])

  async function logout() {
    try {
      await api('/auth/logout', { method: 'POST' })
    } catch (err) {
      if (err.status !== 401) return setError(err.message)
    }
    sessionStorage.removeItem('token')
    setError('')
    setUser(null)
  }

  if (!user) return <Login onLogin={setUser} />
  return <Shell user={user} onLogout={logout} error={error} />
}
