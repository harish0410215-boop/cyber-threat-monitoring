import { useState } from 'react'
import Table, { Badge, time } from '../components/Table.jsx'
import useData, { expired } from '../hooks/useData.js'
import { api } from '../services/api.js'

export default function Alerts({ seconds, limit = 100 }) {
  const { data, error, load } = useData(`/alerts?limit=${limit}`, seconds)
  const [problem, setProblem] = useState('')

  async function update(id, status) {
    try {
      await api(`/alerts/${id}`, { method: 'PATCH', body: JSON.stringify({ status }) })
      setProblem('')
    } catch (err) {
      expired(err)
      setProblem(err.message)
    }
    load()
  }

  return (
    <section className="panel">
      <h2>Security alerts</h2>
      {(error || problem) && <p role="alert">{problem || error}</p>}
      {data && <Table
        empty="No alerts yet."
        head={['Time', 'Source IP', 'Severity (rule)', 'Reason', 'Status', 'Action']}
        rows={data.map((a) => ({ key: a.id, cells: [
          time(a.created_at), a.event.source_ip, <Badge value={a.detection.severity} />,
          a.detection.reason, a.status,
          <>
            {a.status === 'New' && <button onClick={() => update(a.id, 'Acknowledged')}>Acknowledge</button>}{' '}
            {a.status !== 'Resolved' && <button onClick={() => update(a.id, 'Resolved')}>Resolve</button>}
          </>
        ] }))} />}
    </section>
  )
}
