import { useEffect, useRef, useState } from 'react'
import Table, { Badge, time } from '../components/Table.jsx'

export default function Live() {
  const socket = useRef(null)
  const [connected, setConnected] = useState(false)
  const [running, setRunning] = useState(false)
  const [events, setEvents] = useState([])
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [sound, setSound] = useState(true)
  const audio = useRef(null)
  const soundOn = useRef(true)
  soundOn.current = sound

  function beep() {
    const ctx = audio.current
    if (!ctx || !soundOn.current) return
    const tone = ctx.createOscillator()
    tone.frequency.value = 880
    tone.connect(ctx.destination)
    tone.start()
    tone.stop(ctx.currentTime + 0.3)
  }

  function start() {
    audio.current ||= new AudioContext() // browsers allow sound only after a click
    audio.current.resume()
    send('start')
  }

  useEffect(() => {
    const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${scheme}://${window.location.host}/api/ws/monitor`)
    let closing = false
    socket.current = ws
    setError('')
    ws.onopen = () => ws.send(JSON.stringify({ token: sessionStorage.getItem('token') }))
    ws.onmessage = (message) => {
      const data = JSON.parse(message.data)
      if (data.type === 'status') {
        setConnected(true)
        setRunning(data.running)
      } else {
        if (data.event.detection.severity === 'High') beep()
        setEvents((old) => [data.event, ...old].slice(0, 50))
      }
    }
    ws.onclose = (e) => {
      if (closing) return
      setConnected(false)
      setRunning(false)
      if (e.code === 4401) {
        sessionStorage.removeItem('token')
        window.location.reload()
      } else {
        setError(e.reason || 'Connection lost. Check the backend, then reconnect.')
      }
    }
    return () => { closing = true; ws.close() }
  }, [attempt])

  const send = (action) => socket.current.send(JSON.stringify({ action }))

  return (
    <section className="panel">
      <h2>Live monitoring (simulated)</h2>
      <p>Status: {!connected ? 'Disconnected' : running ? 'Monitoring' : 'Stopped'}</p>
      <button disabled={!connected || running} onClick={start}>Start monitoring</button>{' '}
      <button disabled={!connected || !running} onClick={() => send('stop')}>Stop</button>{' '}
      {error && <button onClick={() => setAttempt(attempt + 1)}>Reconnect</button>}
      <label><input type="checkbox" style={{ display: 'inline', width: 'auto' }} checked={sound}
        onChange={(e) => setSound(e.target.checked)} /> Sound on high-severity events</label>
      {error && <p role="alert">{error}</p>}
      <Table
        empty="No events yet. Press Start monitoring."
        head={['Time', 'Source IP', 'Destination IP', 'Type', 'Status', 'Score', 'Severity (rule)']}
        rows={events.map((e) => ({ key: e.id, cells: [
          time(e.timestamp), e.source_ip, e.destination_ip, e.event_type,
          <Badge value={e.detection.classification} />, e.detection.anomaly_score,
          <Badge value={e.detection.severity} />
        ] }))} />
    </section>
  )
}
