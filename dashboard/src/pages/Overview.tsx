import { useEffect, useState } from 'react'
import { Phone, AlertTriangle, Bot, Zap, TrendingUp } from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts'
import { RiskScoreGauge } from '../components/RiskScoreGauge'
import { CallCard } from '../components/CallCard'
import { ScamTypeBreakdown } from '../components/ScamTypeBreakdown'
import { AudioWaveform } from '../components/AudioWaveform'
import { fetchStats } from '../api/client'

interface DashboardStats {
  totalCallsAnalyzed: number
  scamCallsDetected: number
  deepfakeCallsDetected: number
  topScamSignal: string
  recentAlerts: any[]
  weeklyTrend: { date: string; scams: number }[]
}

function StatCard({
  label, value, icon: Icon, color, subtitle,
}: {
  label: string
  value: string | number
  icon: any
  color: string
  subtitle?: string
}) {
  return (
    <div
      style={{
        background: '#0f0f0f',
        border: '1px solid rgba(255,255,255,0.06)',
        borderRadius: 20,
        padding: '24px 28px',
        display: 'flex',
        gap: 16,
        alignItems: 'flex-start',
        transition: 'all 0.3s ease',
        cursor: 'default',
      }}
      onMouseEnter={e => {
        ;(e.currentTarget as HTMLElement).style.background = '#141414'
        ;(e.currentTarget as HTMLElement).style.borderColor = `${color}30`
      }}
      onMouseLeave={e => {
        ;(e.currentTarget as HTMLElement).style.background = '#0f0f0f'
        ;(e.currentTarget as HTMLElement).style.borderColor = 'rgba(255,255,255,0.06)'
      }}
    >
      <div
        style={{
          width: 44,
          height: 44,
          borderRadius: 12,
          background: `${color}1a`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
        }}
      >
        <Icon size={22} color={color} />
      </div>
      <div>
        <div
          style={{
            fontSize: 32,
            fontWeight: 800,
            color: '#f5f5f5',
            lineHeight: 1.1,
            fontVariantNumeric: 'tabular-nums',
          }}
        >
          {typeof value === 'number' ? value.toLocaleString() : value}
        </div>
        <div style={{ fontFamily: "'Instrument Serif', serif", fontStyle: 'italic', fontSize: 13, color: 'rgba(255,255,255,0.35)', marginTop: 4 }}>
          {label}
        </div>
        {subtitle && (
          <div style={{ fontSize: 11, color, marginTop: 4, fontWeight: 500 }}>
            {subtitle}
          </div>
        )}
      </div>
    </div>
  )
}

export function Overview() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [pulseScore, setPulseScore] = useState(0)

  useEffect(() => {
    fetchStats().then((data) => {
      setStats(data)
      setLoading(false)
    })
  }, [])

  // Animate demo gauge
  useEffect(() => {
    if (!loading) return
    const interval = setInterval(() => {
      setPulseScore((prev) => {
        const next = prev + 0.012
        return next > 1 ? 0 : next
      })
    }, 50)
    return () => clearInterval(interval)
  }, [loading])

  if (loading) {
    return (
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          height: '60vh',
          gap: 24,
        }}
      >
        <RiskScoreGauge score={pulseScore} size={180} animated label="Connecting to backend..." />
        <p style={{ color: 'rgba(255,255,255,0.35)', fontSize: 13 }}>Loading dashboard...</p>
      </div>
    )
  }

  const detectionRate = stats!.totalCallsAnalyzed > 0
    ? ((stats!.scamCallsDetected / stats!.totalCallsAnalyzed) * 100).toFixed(1)
    : '0.0'

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      {/* Page Header */}
      <div className="page-header">
        <h1 style={{ fontSize: 42, fontWeight: 800, color: '#f5f5f5', letterSpacing: '-0.03em', margin: 0 }}>
          Overview
        </h1>
        <p style={{ fontFamily: "'Instrument Serif', serif", fontStyle: 'italic', fontSize: 16, color: 'rgba(255,255,255,0.35)', margin: '4px 0 0' }}>
          Real-time scam detection monitoring
        </p>
      </div>

      {/* Live monitoring strip */}
      <div
        style={{
          background: '#0f0f0f',
          border: '1px solid rgba(255,255,255,0.06)',
          borderRadius: 20,
          padding: '20px 28px',
          display: 'flex',
          alignItems: 'center',
          gap: 16,
        }}
      >
        <div
          style={{
            width: 10,
            height: 10,
            borderRadius: '50%',
            background: '#10b981',
            animation: 'pulse 2s infinite',
            flexShrink: 0,
          }}
        />
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: 'rgba(255,255,255,0.5)' }}>
            EchoShield Active — Monitoring Calls
          </div>
          <AudioWaveform active height={32} color="#ff4d2d" />
        </div>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 11, color: 'rgba(255,255,255,0.4)' }}>Detection Rate</div>
          <div style={{ fontSize: 24, fontWeight: 800, color: '#ff4d2d' }}>
            {detectionRate}%
          </div>
        </div>
      </div>

      {/* Stat Grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: 16,
        }}
      >
        <StatCard
          label="Total Calls Analyzed"
          value={stats!.totalCallsAnalyzed}
          icon={Phone}
          color="#8b5cf6"
        />
        <StatCard
          label="Scam Calls Detected"
          value={stats!.scamCallsDetected}
          icon={AlertTriangle}
          color="#ef4444"
          subtitle={`${detectionRate}% detection rate`}
        />
        <StatCard
          label="Deepfakes Found"
          value={stats!.deepfakeCallsDetected}
          icon={Bot}
          color="#10b981"
          subtitle="AI-generated voice"
        />
        <StatCard
          label="Top Signal"
          value={stats!.topScamSignal.replace('_', ' ')}
          icon={Zap}
          color="#f59e0b"
          subtitle="Most common pattern"
        />
      </div>

      {/* Main content grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 340px',
          gap: 28,
          alignItems: 'start',
        }}
      >
        {/* Weekly trend chart */}
        <div
          style={{
            background: '#0f0f0f',
            border: '1px solid rgba(255,255,255,0.06)',
            borderRadius: 20,
            padding: '24px 28px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 24 }}>
            <TrendingUp size={16} color="#ff4d2d" />
            <h2 style={{ margin: 0, fontSize: 13, textTransform: 'uppercase', fontWeight: 600, color: 'rgba(255,255,255,0.6)', letterSpacing: '0.04em' }}>
              Scam Detections — Last 7 Days
            </h2>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={stats!.weeklyTrend}>
              <defs>
                <linearGradient id="scamGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ff4d2d" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#ff4d2d" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis
                dataKey="date"
                tick={{ fill: 'rgba(255,255,255,0.35)', fontSize: 11 }}
                tickFormatter={(v) => v.slice(5)}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: 'rgba(255,255,255,0.35)', fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: '#0f0f0f',
                  border: '1px solid rgba(255,255,255,0.08)',
                  borderRadius: 12,
                  color: '#f5f5f5',
                  fontSize: 12,
                }}
                labelFormatter={(v) => `Date: ${v}`}
              />
              <Area
                type="monotone"
                dataKey="scams"
                stroke="#ff4d2d"
                strokeWidth={2}
                fill="url(#scamGrad)"
                dot={{ fill: '#ff4d2d', r: 3 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Signal breakdown */}
        <div
          style={{
            background: '#0f0f0f',
            border: '1px solid rgba(255,255,255,0.06)',
            borderRadius: 20,
            padding: '24px 28px',
          }}
        >
          <h2 style={{ margin: '0 0 24px', fontSize: 13, textTransform: 'uppercase', fontWeight: 600, color: 'rgba(255,255,255,0.6)', letterSpacing: '0.04em' }}>
            Signal Distribution
          </h2>
          <ScamTypeBreakdown />
        </div>
      </div>

      {/* Recent alerts */}
      <div
        style={{
          background: '#0f0f0f',
          border: '1px solid rgba(255,255,255,0.06)',
          borderRadius: 20,
          padding: '24px 28px',
        }}
      >
        <h2 style={{ margin: '0 0 24px', fontSize: 13, textTransform: 'uppercase', fontWeight: 600, color: 'rgba(255,255,255,0.6)', letterSpacing: '0.04em' }}>
          Recent Alerts
        </h2>
        {stats!.recentAlerts.length === 0 ? (
          <div className="fade-in" style={{ color: 'rgba(255,255,255,0.35)', fontSize: 13, textAlign: 'center', padding: '24px 0' }}>
            No scam calls detected yet. Shield is active.
          </div>
        ) : (
          <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {stats!.recentAlerts.map((call: any) => (
              <CallCard key={call.id} call={call} compact />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
