
import { useEffect, useRef, useState } from 'react'
import { Camera, ShieldCheck, UserCheck } from 'lucide-react'
import { api } from '../services/api.js'

function Photo({ id }) {
  const [src, setSrc] = useState('')

  useEffect(() => {
    let url
    fetch(`/api/face/alerts/${id}/photo`, {
      headers: { Authorization: `Bearer ${sessionStorage.getItem('token')}` }
    })
      .then(r => (r.ok ? r.blob() : null))
      .then(blob => { if (blob) setSrc(url = URL.createObjectURL(blob)) })
      .catch(() => {})
    return () => url && URL.revokeObjectURL(url)
  }, [id])

  return src ? <img src={src} alt="Unknown person" width="80" style={{ borderRadius: 8 }} /> : null
}

export default function FaceSecurity() {
  const videoRef = useRef(null)
  const streamRef = useRef(null)

  const [consent, setConsent] = useState(false)
  const [cameraOn, setCameraOn] = useState(false)
  const [registered, setRegistered] = useState(false)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [alerts, setAlerts] = useState([])

  const loadAlerts = () => api('/face/alerts').then(setAlerts).catch(e => setMessage(e.message))
  useEffect(() => { loadAlerts() }, [])

  async function removeAlert(id) {
    try {
      await api(`/face/alerts/${id}`, { method: 'DELETE' })
      await loadAlerts()
    } catch (error) {
      setMessage(error.message)
    }
  }

  async function verifyMyFace() {
    const video = videoRef.current
    if (!video || video.videoWidth === 0) {
      setMessage('Camera is not ready. Please try again.')
      return
    }
    setLoading(true)
    setMessage('Checking face...')
    try {
      const canvas = document.createElement('canvas')
      canvas.width = video.videoWidth
      canvas.height = video.videoHeight
      const images = []
      for (let i = 0; i < 5; i++) {
        canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)
        images.push(canvas.toDataURL('image/jpeg'))
        await new Promise(resolve => setTimeout(resolve, 400))
      }
      const result = await api('/face/verify', { method: 'POST', body: JSON.stringify({ images }) })
      setMessage(`${result.matched ? '✅ Matched' : '🚨 Unknown face! Alert saved'} (distance ${result.distance})`)
      await loadAlerts()
    } catch (error) {
      setMessage(error.message)
    } finally {
      setLoading(false)
      stopCamera()
    }
  }

  useEffect(() => {
    api('/face/status')
      .then(data => setRegistered(Boolean(data.registered)))
      .catch(error => setMessage(error.message))

    return () => {
      streamRef.current?.getTracks().forEach(track => track.stop())
    }
  }, [])

  async function startCamera() {
    if (!consent) {
      setMessage('Please give consent first.')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: false
      })

      streamRef.current = stream
      videoRef.current.srcObject = stream
      await videoRef.current.play()

      setCameraOn(true)
      setMessage('Camera started successfully.')
    } catch {
      setMessage('Camera permission denied or unavailable.')
    }
  }

  function stopCamera() {
    streamRef.current?.getTracks().forEach(track => track.stop())
    streamRef.current = null
    setCameraOn(false)
  }

  async function registerFace() {
    if (!consent || !cameraOn) {
      setMessage('Give consent and start the camera first.')
      return
    }

    const video = videoRef.current

    if (!video || video.videoWidth === 0) {
      setMessage('Camera is not ready. Please try again.')
      return
    }

    setLoading(true)
    setMessage('Collecting 10 face samples...')

    try {
      const canvas = document.createElement('canvas')
      canvas.width = video.videoWidth
      canvas.height = video.videoHeight

      const context = canvas.getContext('2d')
      const images = []

      for (let i = 0; i < 10; i++) {
        context.drawImage(video, 0, 0, canvas.width, canvas.height)
        images.push(canvas.toDataURL('image/jpeg'))
        await new Promise(resolve => setTimeout(resolve, 400))
      }

      setMessage('Uploading face samples...')

      const result = await api('/face/register', {
        method: 'POST',
        body: JSON.stringify({ images })
      })

      setRegistered(Boolean(result.registered))
      setMessage(result.message || 'Face registration successful!')
    } catch (error) {
      setMessage(error.message || 'Face registration failed.')
    } finally {
      setLoading(false)
      stopCamera()
    }
  }

  return (
    <div className="page">
      <h2>Face Security</h2>
      <p>Register your face for account security.</p>

      <section className="card">
        <h3><Camera size={20} /> Face Registration</h3>

        <video
          ref={videoRef}
          autoPlay
          muted
          playsInline
          style={{
            width: '100%',
            maxWidth: '480px',
            background: '#111',
            borderRadius: '12px'
          }}
        />

        <p>
          <label>
            <input
              type="checkbox"
              checked={consent}
              onChange={e => setConsent(e.target.checked)}
            />
            I consent to face registration and checking. If a face does not match, its photo is saved as a security record.
          </label>
        </p>

        <button onClick={startCamera} disabled={!consent || cameraOn || loading}>
          Start Camera
        </button>

        <button
          onClick={registerFace}
          disabled={!cameraOn || loading}
        >
          {loading ? 'Registering...' : 'Register My Face'}
        </button>

        <button onClick={verifyMyFace} disabled={!cameraOn || loading || !registered}>
          Verify My Face
        </button>

        <button onClick={stopCamera} disabled={!cameraOn || loading}>
          Stop Camera
        </button>
      </section>

      <section className="card">
        <h3><ShieldCheck size={20} /> Registration Status</h3>

        {registered
          ? <p><UserCheck color="green" /> Registered</p>
          : <p>Not Registered</p>}

        {message && <p role="status">{message}</p>}
      </section>

      <section className="card">
        <h3>Unknown face alerts</h3>
        {alerts.length === 0 && <p>No alerts yet.</p>}
        {alerts.map(a => (
          <div key={a.id}>
            <p>🚨 {new Date(a.time).toLocaleString()} (distance {a.distance})</p>
            {a.photo && <Photo id={a.id} />}
            <button onClick={() => removeAlert(a.id)}>Delete</button>
          </div>
        ))}
      </section>
    </div>
  )
}