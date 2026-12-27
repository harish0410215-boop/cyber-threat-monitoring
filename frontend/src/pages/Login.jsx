import { useState } from 'react'
import { api } from '../services/api.js'

export default function Login({ onLogin }) {
  const [form, setForm] = useState({ username: '', password: '' })
  const [error, setError] = useState('')
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setError('')
    try {
      const data = await api('/auth/login', { method: 'POST', body: JSON.stringify(form) })
      sessionStorage.setItem('token', data.token)
      onLogin(data.username)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h1>Admin login</h1>
      <label>Username<input name="username" value={form.username} onChange={change} required /></label>
      <label>Password<input name="password" type="password" value={form.password} onChange={change} required /></label>
      {error && <p role="alert">{error}</p>}
      <button type="submit">Log in</button>
    </form>
  )
}
