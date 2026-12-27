import ChartCard, { traffic } from '../components/Charts.jsx'
import useData from '../hooks/useData.js'

export default function Analytics({ seconds }) {
  const { data: d, error } = useData('/analytics', seconds)
  if (!d) return <p>{error || 'Loading…'}</p>
  return (
    <div className="grid">
      <ChartCard title="Events over time" type="line" values={traffic(d.events_per_minute_utc)} />
      <ChartCard title="ML classification" type="bar" values={{ Normal: d.normal, Suspicious: d.suspicious, Anomalous: d.anomalous }} />
      <ChartCard title="Severity (rule-based)" type="bar" color="#60a5fa" values={d.severity} />
      <ChartCard title="Event categories" type="bar" values={d.event_types} />
    </div>
  )
}
