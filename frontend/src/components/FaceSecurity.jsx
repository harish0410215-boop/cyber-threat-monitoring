
import { useEffect, useRef, useState } from 'react'
import { Camera, ShieldCheck, UserCheck, XCircle } from 'lucide-react'
import { api } from '../services/api.js'

export default function FaceSecurity() {
  const videoRef = useRef(null)
  const streamRef = useRef(null)

  const [consent, setConsent] = useState(false)
  const [cameraOn, setCameraOn] = useState(false)
  const [registered, setRegistered] = useState(false)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api('/face/status')
      .then(data => setRegistered(data.registered))
      .catch(() => setMessage('Please login to check face status.'))

    return () => stopCamera()
  }, [])

  async function startCamera() {
    if (!consent) {
      setMessage('Please provide consent before using the camera.')
      return
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
        audio: false
      })

      streamRef.current = stream
      videoRef.current.srcObject = stream
      await videoRef.current.play()

      setCameraOn(true)
      setMessage('Camera started. Keep your face clearly visible.')
    } catch {
      setMessage('Camera permission denied or camera unavailable.')
    }
  }

  function stopCamera() {
    streamRef.current?.getTracks().forEach(track => track.stop())
    streamRef.current = null
    setCameraOn(false)
  }

  async function registerFace() {
    if (!consent || !cameraOn || !videoRef.current) {
      setMessage('Please enable consent and camera first.')
      return
    }

    setLoading(true)
    setMessage('Capturing face samples...')

    try {
      const video = videoRef.current
      const canvas = document.createElement('canvas')
      canvas.width = 640
      canvas.height = 480

      const context = canvas.getContext('2d')
      const images = []

      for (let i = 0; i < 10; i++) {
        context.drawImage(video, 0, 0, 640, 480)
        images.push(canvas.toDataURL('image/jpeg').split(',')[1])
        await new Promise(resolve => setTimeout(resolve, 500))
      }

      const result = await api('/face/register', {
        method: 'POST',
        body: JSON.stringify({ images })
      })

      setRegistered(true)
      setMessage(result.message)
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
      <p>Register your own face for the security prototype.</p>

      <section className="card">
        <h3>
          <Camera size={20} /> Face Registration
        </h3>

        <div style={{ margin: '16px 0' }}>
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
        </div>

        <label style={{ display: 'block', margin: '16px 0' }}>
          <input
            type="checkbox"
            checked={consent}
            onChange={e => setConsent(e.target.checked)}
          />
          {' '}I consent to capturing and securely storing my face
          samples for my own account registration.
        </label>

        <button onClick={startCamera} disabled={!consent || cameraOn}>
          Start Camera
        </button>

        <button
          onClick={registerFace}
          disabled={!cameraOn || loading}
          style={{ marginLeft: '10px' }}
        >
          {loading ? 'Registering...' : 'Register My Face'}
        </button>

        <button onClick={stopCamera} style={{ marginLeft: '10px' }}>
          Stop Camera
        </button>
      </section>

      <section className="card" style={{ marginTop: '20px' }}>
        <h3><ShieldCheck size={20} /> Registration Status</h3>

        {registered
          ? <p><UserCheck color="green" /> Face profile registered</p>
          : <p><XCircle color="orange" /> Face profile not registered</p>}

        {message && <p role="status">{message}</p>}
      </section>
    </div>
  )
}
