import { ArcElement, BarElement, CategoryScale, Chart, Legend, LinearScale, LineElement, PointElement, Tooltip } from 'chart.js'
import { Bar, Doughnut, Line } from 'react-chartjs-2'

Chart.register(ArcElement, BarElement, CategoryScale, Legend, LinearScale, LineElement, PointElement, Tooltip)
Chart.defaults.color = '#a9c1e0'
Chart.defaults.borderColor = '#1d3357'

const kinds = { line: Line, bar: Bar, doughnut: Doughnut }

export default function ChartCard({ title, type, values, color = '#22d3ee' }) {
  const Kind = kinds[type]
  const data = {
    labels: Object.keys(values),
    datasets: [{
      label: 'Events',
      data: Object.values(values),
      borderColor: color,
      backgroundColor: type === 'doughnut' ? ['#34d399', '#fbbf24', '#f87171'] : color
    }]
  }
  return (
    <section className="panel">
      <h2>{title}</h2>
      <div className="chart"><Kind data={data} options={{ maintainAspectRatio: false }} /></div>
    </section>
  )
}

export const traffic = (rows) => Object.fromEntries(rows.map((r) => {
  const local = new Date(`${r.time.replace(' ', 'T')}:00Z`)
  return [local.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }), r.count]
}))
