import { useState } from 'react'
import { Badge } from '../components/Table.jsx'
import { expired } from '../hooks/useData.js'
import { api } from '../services/api.js'

const fields = { port: 'Port', bytes_sent: 'Bytes sent', duration: 'Duration (seconds)', failed_logins: 'Failed logins' }

export default function Detect() {
  const [form, setForm] = useState({ port: 22, bytes_sent: 4000, duration: 3, failed_logins: 30 })
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  async function check(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    try {
      const body = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, Number(v)]))
      setResult(await api('/detect', { method: 'POST', body: JSON.stringify(body) }))
    } catch (err) {
      expired(err)
      setError(err.status === 422 ? 'Check the values: they are out of range.' : err.message)
    }
  }

  return (
    <form className="panel narrow" onSubmit={check}>
      <h2>Test an event with the AI model</h2>
      {Object.entries(fields).map(([name, label]) => (
        <label key={name}>{label}
          <input type="number" min="0" step={name === 'duration' ? 'any' : 1} required value={form[name]}
            onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
        </label>
      ))}
      <button type="submit">Run detection</button>
      {error && <p role="alert">{error}</p>}
      {result && (
        <div>
          <p>ML result: <Badge value={result.classification} /> (anomaly score {result.anomaly_score})</p>
          <p>Severity (rule estimate): <Badge value={result.severity} /></p>
          <p>{result.reason}</p>
        </div>
      )}
    </form>
  )
}
