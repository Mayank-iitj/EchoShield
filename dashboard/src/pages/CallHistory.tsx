import { useEffect, useState } from 'react'
import { fetchHistory } from '../api/client'
import { CallCard } from '../components/CallCard'

type SortKey = 'time' | 'risk' | 'duration'
type FilterKey = 'all' | 'scam' | 'safe' | 'deepfake'

export function CallHistory() {
  const [calls, setCalls] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [sortBy, setSortBy] = useState<SortKey>('time')
  const [filterBy, setFilterBy] = useState<FilterKey>('all')

  useEffect(() => {
    fetchHistory().then((data) => { setCalls(data); setLoading(false) })
  }, [])

  const filtered = calls
    .filter((c) => {
      if (filterBy === 'scam') return c.alertTriggered || c.userReportedAsScam
      if (filterBy === 'safe') return !c.alertTriggered && !c.userReportedAsScam
      if (filterBy === 'deepfake') return (c.deepfakeConfidence || 0) > 0.6
      return true
    })
    .sort((a, b) => {
      if (sortBy === 'risk') return (b.peakRiskScore || 0) - (a.peakRiskScore || 0)
      if (sortBy === 'duration') return (b.durationSeconds || 0) - (a.durationSeconds || 0)
      return new Date(b.callTimestamp).getTime() - new Date(a.callTimestamp).getTime()
    })

  const FILTERS: { key: FilterKey; label: string }[] = [
    { key: 'all', label: 'All Calls' },
    { key: 'scam', label: '🚨 Scam' },
    { key: 'safe', label: '✅ Safe' },
    { key: 'deepfake', label: '🤖 Deepfake' },
  ]

  const btnStyle = (active: boolean) => ({
    padding: '8px 16px', borderRadius: 8, border: 'none', cursor: 'pointer',
    fontSize: 12, fontWeight: 500 as const, fontFamily: 'Outfit',
    background: active ? 'rgba(255,77,45,0.15)' : 'transparent',
    color: active ? '#ff7d4e' : 'rgba(255,255,255,0.35)',
    transition: 'all 0.3s ease',
  })

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      <div>
        <h1 style={{ fontSize: 42, fontWeight: 800, color: '#f5f5f5', letterSpacing: '-0.03em', margin: 0 }}>Call History</h1>
        <p style={{ fontFamily: "'Instrument Serif', serif", fontStyle: 'italic', fontSize: 16, color: 'rgba(255,255,255,0.35)', margin: '4px 0 0' }}>Full log of analyzed calls with risk breakdown</p>
      </div>
      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
        <div style={{ display: 'flex', background: 'rgba(255,255,255,0.04)', borderRadius: 12, padding: 4, gap: 2 }}>
          {FILTERS.map(f => (
            <button key={f.key} id={`filter-${f.key}`} onClick={() => setFilterBy(f.key)} style={btnStyle(filterBy === f.key)}>{f.label}</button>
          ))}
        </div>
        <select value={sortBy} onChange={e => setSortBy(e.target.value as SortKey)}
          style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 10, color: 'rgba(255,255,255,0.6)', fontSize: 12, padding: '8px 14px', cursor: 'pointer' }}>
          <option value="time" style={{ background: '#0f0f0f' }}>Newest First</option>
          <option value="risk" style={{ background: '#0f0f0f' }}>Highest Risk</option>
          <option value="duration" style={{ background: '#0f0f0f' }}>Longest Call</option>
        </select>
        <div style={{ marginLeft: 'auto', color: 'rgba(255,255,255,0.3)', fontSize: 12 }}>{filtered.length} calls</div>
      </div>
      {loading ? (
        <div style={{ color: 'rgba(255,255,255,0.3)', textAlign: 'center', padding: '60px 0' }}>Loading...</div>
      ) : filtered.length === 0 ? (
        <div style={{ color: 'rgba(255,255,255,0.3)', textAlign: 'center', padding: '60px 0' }}>No calls match the selected filter.</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {filtered.map(call => <CallCard key={call.id} call={call} />)}
        </div>
      )}
    </div>
  )
}
