import { useState } from 'react'
import ChartCard, { traffic } from '../components/Charts.jsx'
import useData, { expired } from '../hooks/useData.js'
import { api } from '../services/api.js'
import Alerts from './Alerts.jsx'
import Events from './Events.jsx'

export default function Overview({ seconds }) {
  const stats = useData('/stats', seconds)
  const analytics = useData('/analytics', seconds)
  const [problem, setProblem] = useState('')
  const [version, setVersion] = useState(0)

  async function generate() {
    try {
      await api('/events/simulate?count=20', { method: 'POST' })
      setProblem('')
      stats.load()
      analytics.load()
      setVersion((v) => v + 1)
    } catch (err) {
      expired(err)
      setProblem(err.message)
    }
  }

  const s = stats.data
  return (
    <>
      <button onClick={generate}>Generate 20 simulated events</button>
      {(problem || stats.error) && <p role="alert">{problem || stats.error}</p>}
      {s && (
        <div className="cards">
          {[['Total events', s.total_events], ['Normal', s.normal], ['Suspicious', s.suspicious],
            ['Anomalous', s.anomalous], ['Open high-risk alerts', s.open_high_alerts],
            ['Monitoring', seconds ? `Refresh every ${seconds}s` : 'Paused']].map(([label, value]) => (
            <div className="panel" key={label}><p>{label}</p><strong>{value}</strong></div>
          ))}
        </div>
      )}
      {analytics.data && s && (
        <div className="grid">
          <ChartCard title="Network traffic per minute" type="line" values={traffic(analytics.data.events_per_minute_utc)} />
          <ChartCard title="AI detection results" type="doughnut" values={{ Normal: s.normal, Suspicious: s.suspicious, Anomalous: s.anomalous }} />
        </div>
      )}
      <Alerts key={`a${version}`} seconds={seconds} limit={5} />
      <Events key={`e${version}`} seconds={seconds} limit={8} />
    </>
  )
}
