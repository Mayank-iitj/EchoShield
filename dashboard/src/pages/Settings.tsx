import { useState } from 'react'
import { Shield, Bell, RefreshCw, Database, Phone } from 'lucide-react'

function SettingRow({ icon: Icon, title, description, children }: {
  icon: any; title: string; description: string; children: React.ReactNode
}) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '18px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
      <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
        <div style={{ width: 38, height: 38, borderRadius: 10, background: 'rgba(255,77,45,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
          <Icon size={16} color="#ff7d4e" />
        </div>
        <div>
          <div style={{ fontSize: 13, fontWeight: 600, color: '#f5f5f5' }}>{title}</div>
          <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.35)', marginTop: 2 }}>{description}</div>
        </div>
      </div>
      {children}
    </div>
  )
}

function Toggle({ id, checked, onChange }: { id: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <button id={id} onClick={() => onChange(!checked)} style={{
      width: 46, height: 24, borderRadius: 12, border: 'none', cursor: 'pointer',
      background: checked ? '#ff4d2d' : 'rgba(255,255,255,0.08)',
      position: 'relative', transition: 'background 0.2s', flexShrink: 0,
    }}>
      <div style={{
        position: 'absolute', top: 3, left: checked ? 25 : 3, width: 18, height: 18,
        borderRadius: '50%', background: '#fff', transition: 'left 0.2s',
      }} />
    </button>
  )
}

export function Settings() {
  const [threshold, setThreshold] = useState(0.72)
  const [syncEnabled, setSyncEnabled] = useState(true)
  const [hapticEnabled, setHapticEnabled] = useState(true)
  const [hud, setHud] = useState(true)
  const [retention, setRetention] = useState(90)
  const [saved, setSaved] = useState(false)

  const save = () => {
    setSaved(true)
    setTimeout(() => setSaved(false), 2500)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      <div>
        <h1 style={{ fontSize: 42, fontWeight: 800, color: '#f5f5f5', letterSpacing: '-0.03em', margin: 0 }}>Settings</h1>
        <p style={{ fontFamily: "'Instrument Serif', serif", fontStyle: 'italic', fontSize: 16, color: 'rgba(255,255,255,0.35)', margin: '4px 0 0' }}>Configure EchoShield detection and privacy preferences</p>
      </div>

      {/* Detection */}
      <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: '24px 28px' }}>
        <h2 style={{ margin: '0 0 4px', fontSize: 15, fontWeight: 700, color: '#f5f5f5' }}>Detection Settings</h2>
        <p style={{ margin: '0 0 16px', fontSize: 12, color: 'rgba(255,255,255,0.3)' }}>Tune sensitivity and alert behavior</p>

        <SettingRow icon={Shield} title="Alert Threshold" description={`Risk score must exceed ${Math.round(threshold * 100)}% to trigger alert`}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 4 }}>
            <span style={{ fontSize: 18, fontWeight: 700, color: '#ff7d4e' }}>{Math.round(threshold * 100)}%</span>
            <input id="threshold-slider" type="range" min="50" max="95" value={Math.round(threshold * 100)}
              onChange={e => setThreshold(Number(e.target.value) / 100)}
              style={{ width: 120, accentColor: '#ff4d2d' }} />
          </div>
        </SettingRow>

        <SettingRow icon={Bell} title="Haptic Alert" description="Vibrate device when scam detected mid-call">
          <Toggle id="toggle-haptic" checked={hapticEnabled} onChange={setHapticEnabled} />
        </SettingRow>

        <SettingRow icon={Phone} title="HUD Overlay" description="Show floating risk banner during active call">
          <Toggle id="toggle-hud" checked={hud} onChange={setHud} />
        </SettingRow>
      </div>

      {/* Privacy */}
      <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: '24px 28px' }}>
        <h2 style={{ margin: '0 0 4px', fontSize: 15, fontWeight: 700, color: '#f5f5f5' }}>Privacy & Sync</h2>
        <p style={{ margin: '0 0 16px', fontSize: 12, color: 'rgba(255,255,255,0.3)' }}>All audio is processed on-device. Only metadata is optionally synced.</p>

        <SettingRow icon={RefreshCw} title="Cloud Sync" description="Sync anonymized call metadata to dashboard (no audio ever leaves device)">
          <Toggle id="toggle-sync" checked={syncEnabled} onChange={setSyncEnabled} />
        </SettingRow>

        <SettingRow icon={Database} title="Data Retention" description={`Auto-delete on-device logs after ${retention} days`}>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 4 }}>
            <span style={{ fontSize: 18, fontWeight: 700, color: '#ff7d4e' }}>{retention} days</span>
            <input id="retention-slider" type="range" min="7" max="365" value={retention}
              onChange={e => setRetention(Number(e.target.value))}
              style={{ width: 120, accentColor: '#ff4d2d' }} />
          </div>
        </SettingRow>
      </div>

      {/* Privacy note */}
      <div style={{ background: 'rgba(16,185,129,0.06)', border: '1px solid rgba(16,185,129,0.15)', borderRadius: 16, padding: '18px 22px' }}>
        <div style={{ fontSize: 13, fontWeight: 600, color: '#10b981', marginBottom: 6 }}>🔒 Privacy Guarantee</div>
        <ul style={{ margin: 0, padding: '0 0 0 18px', color: 'rgba(255,255,255,0.5)', fontSize: 12, lineHeight: 1.8 }}>
          <li>All audio is processed 100% on-device via TFLite</li>
          <li>No audio is ever transmitted or stored externally</li>
          <li>Phone numbers are SHA-256 hashed before any sync</li>
          <li>You can disable sync entirely — app works fully offline</li>
        </ul>
      </div>

      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <button id="save-settings-btn" onClick={save} style={{
          padding: '11px 32px', borderRadius: 12, border: 'none', cursor: 'pointer',
          background: saved ? '#10b981' : '#ff4d2d',
          boxShadow: saved ? 'none' : '0 0 24px rgba(255,77,45,0.2)',
          color: '#fff', fontSize: 13, fontWeight: 600, transition: 'all 0.3s ease',
        }}>
          {saved ? '✓ Saved' : 'Save Settings'}
        </button>
      </div>
    </div>
  )
}
