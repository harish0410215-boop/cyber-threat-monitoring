import { useState } from 'react'
import Table, { Badge, time } from '../components/Table.jsx'
import useData from '../hooks/useData.js'

const today = () => new Date().toLocaleDateString('en-CA') // YYYY-MM-DD, local

const columns = ['Time', 'Source IP', 'Destination IP', 'Type', 'ML result', 'Score', 'Severity (rule)', 'Reason']
const values = (e) => [e.source_ip, e.destination_ip, e.event_type, e.detection.classification,
  e.detection.anomaly_score, e.detection.severity, e.detection.reason]

function download(day, rows) {
  const lines = [['Simulated data'], columns,
    ...rows.map((e) => [new Date(e.timestamp).toLocaleString(), ...values(e)])]
  const text = lines.map((l) => l.map((v) => `"${String(v).replaceAll('"', '""')}"`).join(',')).join('\r\n')
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob(['\ufeff' + text], { type: 'text/csv' }))
  link.download = `security-report-${day}.csv`
  link.click()
  URL.revokeObjectURL(link.href)
}

export default function Reports({ seconds }) {
  const [day, setDay] = useState(today)
  const [severity, setSeverity] = useState('')
  const start = new Date(`${day}T00:00:00`)
  const end = new Date(start)
  end.setDate(end.getDate() + 1)
  const query = `start=${start.toISOString()}&end=${end.toISOString()}${severity && `&severity=${severity}`}`
  const { data, error } = useData(`/reports/events?${query}`, seconds)
  const rows = data || []
  const count = (key, value) => rows.filter((e) => e.detection[key] === value).length

  return (
    <section className="panel">
      <h2>Daily security report (simulated)</h2>
      <label>Date
        <input type="date" value={day} onChange={(e) => e.target.value && setDay(e.target.value)} />
      </label>
      <label>Severity{' '}
        <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
          <option value="">All</option><option>Low</option><option>Medium</option><option>High</option>
        </select>
      </label>
      {error && <p role="alert">{error}</p>}
      <p>Events: {rows.length} | Anomalous: {count('classification', 'Anomalous')} | Suspicious: {count('classification', 'Suspicious')} | High severity: {count('severity', 'High')}</p>
      <button disabled={!rows.length} onClick={() => download(day, rows)}>Export CSV</button>
      <Table
        empty="No events match this date and severity."
        head={columns}
        rows={rows.slice(0, 100).map((e) => {
          const v = values(e)
          v[3] = <Badge value={v[3]} />
          v[5] = <Badge value={v[5]} />
          return { key: e.id, cells: [time(e.timestamp), ...v] }
        })} />
    </section>
  )
}
