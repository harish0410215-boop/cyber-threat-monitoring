import Table, { Badge, time } from '../components/Table.jsx'
import useData from '../hooks/useData.js'

export default function Events({ seconds, limit = 100 }) {
  const { data, error } = useData(`/events?limit=${limit}`, seconds)
  return (
    <section className="panel">
      <h2>Latest network events (simulated)</h2>
      {error && <p role="alert">{error}</p>}
      {data && <Table
        empty="No events yet. Generate some from the Overview page."
        head={['Time', 'Source IP', 'Destination IP', 'Type', 'ML result', 'Score', 'Severity (rule)', 'Reason']}
        rows={data.map((e) => ({ key: e.id, cells: [
          time(e.timestamp), e.source_ip, e.destination_ip, e.event_type,
          <Badge value={e.detection.classification} />, e.detection.anomaly_score,
          <Badge value={e.detection.severity} />, e.detection.reason
        ] }))} />}
    </section>
  )
}
