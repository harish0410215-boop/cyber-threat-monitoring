import { useState } from 'react'
import { expired } from '../hooks/useData.js'
import { api } from '../services/api.js'

export default function Settings({ user, settings, onSave }) {
  const [interval, setSeconds] = useState(settings.interval_seconds)
  const [message, setMessage] = useState('')

  async function save(e) {
    e.preventDefault()
    try {
      const body = { ...settings, interval_seconds: Number(interval) }
      onSave(await api('/settings', { method: 'PUT', body: JSON.stringify(body) }))
      setMessage('Saved')
    } catch (err) {
      expired(err)
      setMessage(err.message)
    }
  }

  return (
    <form className="panel narrow" onSubmit={save}>
      <h2>Settings</h2>
      <p>Admin: {user}</p>
      <label>Refresh interval (1 to 60 seconds)
        <input type="number" min="1" max="60" required value={interval} onChange={(e) => setSeconds(e.target.value)} />
      </label>
      <button type="submit">Save</button>
      <p>{message}</p>
    </form>
  )
}
