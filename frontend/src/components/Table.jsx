export default function Table({ head, rows, empty }) {
  if (!rows.length) return <p>{empty}</p>
  return (
    <div className="scroll">
      <table>
        <thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>{row.cells.map((c, i) => <td key={i}>{c}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export const Badge = ({ value }) => <span className={`badge ${value}`}>{value}</span>
export const time = (iso) => new Date(iso).toLocaleTimeString()
