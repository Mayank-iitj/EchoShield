import { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  LineChart, Line, PieChart, Pie, Cell, Legend,
} from 'recharts'
import { fetchHistory } from '../api/client'
import { ScamTypeBreakdown } from '../components/ScamTypeBreakdown'

const LANG_COLORS: Record<string, string> = { hi: '#6366f1', en: '#10b981', bn: '#f59e0b' }
const LANG_LABELS: Record<string, string> = { hi: 'Hindi', en: 'English', bn: 'Bengali' }

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: '24px 28px' }}>
      <h2 style={{ margin: '0 0 24px', fontSize: 13, textTransform: 'uppercase', fontWeight: 600, color: 'rgba(255,255,255,0.6)', letterSpacing: '0.04em' }}>{title}</h2>
      {children}
    </div>
  )
}

export function Analytics() {
  const [calls, setCalls] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchHistory().then(d => { setCalls(d); setLoading(false) })
  }, [])

  if (loading) return <div style={{ color: 'rgba(255,255,255,0.4)', textAlign: 'center', padding: '80px 0' }}>Loading analytics...</div>

  // Risk score distribution buckets
  const riskBuckets = [
    { range: '0–20%', count: calls.filter(c => c.peakRiskScore < 0.2).length, color: '#10b981' },
    { range: '20–40%', count: calls.filter(c => c.peakRiskScore >= 0.2 && c.peakRiskScore < 0.4).length, color: '#a3e635' },
    { range: '40–60%', count: calls.filter(c => c.peakRiskScore >= 0.4 && c.peakRiskScore < 0.6).length, color: '#f59e0b' },
    { range: '60–80%', count: calls.filter(c => c.peakRiskScore >= 0.6 && c.peakRiskScore < 0.8).length, color: '#f97316' },
    { range: '80–100%', count: calls.filter(c => c.peakRiskScore >= 0.8).length, color: '#ef4444' },
  ]

  // Language distribution
  const langCounts: Record<string, number> = {}
  calls.forEach(c => { if (c.detectedLanguage) langCounts[c.detectedLanguage] = (langCounts[c.detectedLanguage] || 0) + 1 })
  const langData = Object.entries(langCounts).map(([k, v]) => ({ name: LANG_LABELS[k] || k, value: v, key: k }))

  // Deepfake confidence over time (last 20 calls)
  const deepfakeTimeline = calls.slice(0, 20).reverse().map((c, i) => ({
    idx: i + 1,
    deepfake: Math.round((c.deepfakeConfidence || 0) * 100),
    risk: Math.round((c.peakRiskScore || 0) * 100),
  }))

  const ttStyle = { background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 12, color: '#f5f5f5', fontSize: 12 }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      <div className="page-header">
        <h1 style={{ fontSize: 42, fontWeight: 800, color: '#f5f5f5', letterSpacing: '-0.03em', margin: 0 }}>Analytics</h1>
        <p style={{ fontFamily: "'Instrument Serif', serif", fontStyle: 'italic', fontSize: 16, color: 'rgba(255,255,255,0.35)', margin: '4px 0 0' }}>Trends and pattern analysis across {calls.length} analyzed calls</p>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
        <Section title="Risk Score Distribution">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={riskBuckets}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis dataKey="range" tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={ttStyle} />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {riskBuckets.map((b, i) => <Cell key={i} fill={b.color} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Section>
        <Section title="Scam Signal Types">
          <ScamTypeBreakdown />
        </Section>
        <Section title="Deepfake vs Risk Score Over Time">
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={deepfakeTimeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis dataKey="idx" tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 11 }} axisLine={false} tickLine={false} domain={[0, 100]} />
              <Tooltip contentStyle={ttStyle} formatter={(v) => `${Number(v)}%`} />
              <Legend formatter={(v) => <span style={{ color: 'rgba(255,255,255,0.5)', fontSize: 11 }}>{v}</span>} />
              <Line type="monotone" dataKey="deepfake" stroke="#8b5cf6" strokeWidth={2} dot={false} name="Deepfake %" />
              <Line type="monotone" dataKey="risk" stroke="#ff4d2d" strokeWidth={2} dot={false} name="Risk Score %" />
            </LineChart>
          </ResponsiveContainer>
        </Section>
        <Section title="Language Distribution">
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={langData} cx="50%" cy="45%" outerRadius={80} dataKey="value" paddingAngle={3}>
                {langData.map((e) => (
                  <Cell key={e.key} fill={LANG_COLORS[e.key] || '#6b7280'} stroke="transparent" />
                ))}
              </Pie>
              <Tooltip contentStyle={ttStyle} />
              <Legend formatter={(v) => <span style={{ color: 'rgba(255,255,255,0.5)', fontSize: 11 }}>{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </Section>
      </div>
    </div>
  )
}
