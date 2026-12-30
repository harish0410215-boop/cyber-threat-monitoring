import { MessageCircle, X } from 'lucide-react'
import { useState } from 'react'
import { expired } from '../hooks/useData.js'
import { api } from '../services/api.js'

const panel = { position: 'fixed', right: 20, bottom: 80, width: 320, maxWidth: 'calc(100vw - 40px)',
  zIndex: 20, background: '#0e1c35', border: '1px solid #22d3ee' }

export default function ChatBox() {
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [chat, setChat] = useState([{ me: false, text: 'Hi! Ask me about events, alerts, logins or faces.' }])
  const [busy, setBusy] = useState(false)

  async function send(question) {
    const message = question.trim()
    if (!message || busy) return
    setText('')
    setBusy(true)
    setChat((c) => [...c, { me: true, text: message }])
    let reply
    try {
      reply = (await api('/chat', { method: 'POST', body: JSON.stringify({ message }) })).reply
    } catch (err) {
      expired(err)
      reply = err.message
    }
    setChat((c) => [...c, { me: false, text: reply }])
    setBusy(false)
  }

  return (
    <>
      {open && (
        <div className="panel" style={panel}>
          <h2>Security chatbot</h2>
          <div style={{ height: 240, overflowY: 'auto' }} aria-live="polite">
            {chat.map((m, i) => (
              <p key={i} ref={(el) => i === chat.length - 1 && el?.scrollIntoView({ block: 'nearest' })}
                style={{ textAlign: m.me ? 'right' : 'left', color: m.me ? '#22d3ee' : '#e6f1ff' }}>{m.text}</p>
            ))}
          </div>
          {['Today events', 'High risk alerts', 'Login attacks', 'Unknown faces'].map((q) => (
            <button key={q} disabled={busy} onClick={() => send(q)} style={{ margin: 2, padding: '4px 8px' }}>{q}</button>
          ))}
          <input value={text} maxLength={200} placeholder="Type and press Enter" aria-label="Message"
            onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && send(text)} />
        </div>
      )}
      <button aria-label={open ? 'Close chat' : 'Open chat'} onClick={() => setOpen(!open)}
        style={{ position: 'fixed', right: 20, bottom: 20, zIndex: 20, borderRadius: 99, padding: 14 }}>
        {open ? <X size={22} /> : <MessageCircle size={22} />}
      </button>
    </>
  )
}
