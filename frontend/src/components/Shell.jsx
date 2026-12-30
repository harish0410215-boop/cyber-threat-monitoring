
import {
  Activity,
  BarChart3,
  Bell,
  Brain,
  List,
  FileText,
  LogOut,
  Radio,
  Settings as Cog,
  ShieldCheck
} from 'lucide-react'

import { useEffect, useState } from 'react'

import Alerts from '../pages/Alerts.jsx'
import Analytics from '../pages/Analytics.jsx'
import Detect from '../pages/Detect.jsx'
import Events from '../pages/Events.jsx'
import Live from '../pages/Live.jsx'
import Reports from '../pages/Reports.jsx'
import Overview from '../pages/Overview.jsx'
import Settings from '../pages/Settings.jsx'
import FaceSecurity from '../pages/FaceSecurity.jsx'

import ChatBox from './ChatBox.jsx'
import useData from '../hooks/useData.js'

const pages = [
  ['Overview', Activity, Overview],
  ['Live monitoring', Radio, Live],
  ['AI threat detection', Brain, Detect],
  ['Security alerts', Bell, Alerts],
  ['Network events', List, Events],
  ['Analytics', BarChart3, Analytics],
  ['Reports', FileText, Reports],
  ['Face Security', ShieldCheck, FaceSecurity],
  ['Settings', Cog, Settings]
]

export default function Shell({ user, onLogout, error }) {
  const [current, setCurrent] = useState('Overview')
  const [settings, setSettings] = useState(null)

  const { data } = useData('/settings')

  useEffect(() => {
    if (data) setSettings(data)
  }, [data])

  const Page = pages.find((p) => p[0] === current)[2]

  return (
    <div className="shell">
      <nav>
        <h1>Threat Monitor</h1>

        {pages.map(([name, Icon]) => (
          <button
            key={name}
            className={name === current ? 'active' : ''}
            onClick={() => setCurrent(name)}
          >
            <Icon size={18} />
            {name}
          </button>
        ))}

        <button onClick={onLogout}>
          <LogOut size={18} />
          Logout
        </button>
      </nav>

      <main>
        <p className="notice">
          All network data shown here is simulated.
        </p>

        {error && <p role="alert">{error}</p>}

        {settings
          ? <Page
              seconds={settings.interval_seconds}
              user={user}
              settings={settings}
              onSave={setSettings}
            />
          : <p>Loading…</p>}
      </main>
      <ChatBox />
    </div>
  )
}
