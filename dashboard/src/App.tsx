import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { Overview } from './pages/Overview'
import { CallHistory } from './pages/CallHistory'
import { Analytics } from './pages/Analytics'
import { Settings } from './pages/Settings'
import { DemoCalls } from './pages/DemoCalls'
import './index.css'

const NAV_ITEMS = [
  { to: '/',         label: 'Overview',     icon: '⚡' },
  { to: '/history',  label: 'History',      icon: '📋' },
  { to: '/analytics',label: 'Analytics',    icon: '📊' },
  { to: '/demo',     label: 'Demo',         icon: '🎙️' },
  { to: '/settings', label: 'Settings',     icon: '⚙️' },
]

function TopNav() {
  return (
    <header className="top-nav">
      {/* Logo */}
      <div className="nav-logo">
        <div className="nav-logo-icon">⚡</div>
        <div className="nav-logo-text">
          <div className="nav-logo-name">EchoShield</div>
          <div className="nav-logo-sub">Scam Defender</div>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="nav-links">
        {NAV_ITEMS.map(({ to, label, icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            id={`nav-${label.toLowerCase().replace(' ', '-')}`}
          >
            <span className="nav-icon">{icon}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Status */}
      <div className="nav-status">
        <span className="status-dot" />
        <span>Monitoring Active</span>
      </div>
    </header>
  )
}

function App() {
  return (
    <BrowserRouter>
      <div className="app-layout">
        <TopNav />
        <main className="main-content">
          <div className="main-container">
            <Routes>
              <Route path="/"          element={<Overview />} />
              <Route path="/history"   element={<CallHistory />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/demo"      element={<DemoCalls />} />
              <Route path="/settings"  element={<Settings />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
