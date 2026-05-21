import { useMemo } from 'react'
import { Shield, AlertTriangle, Phone, Mic } from 'lucide-react'

interface CallRecord {
  id: string
  callTimestamp: string
  durationSeconds: number
  peakRiskScore: number
  alertTriggered: boolean
  primarySignals: string[]
  deepfakeConfidence: number
  detectedLanguage: string
  userReportedAsScam?: boolean | null
  transcriptSummary?: string | null
}

interface Props {
  call: CallRecord
  compact?: boolean
}

const SIGNAL_COLORS: Record<string, string> = {
  OTP_REQUEST:          '#ef4444',
  URGENCY:              '#f97316',
  IMPERSONATION:        '#8b5cf6',
  FINANCIAL_PRESSURE:   '#ec4899',
  SAFE:                 '#10b981',
}

const SIGNAL_LABELS: Record<string, string> = {
  OTP_REQUEST:          'OTP Request',
  URGENCY:              'Urgency',
  IMPERSONATION:        'Impersonation',
  FINANCIAL_PRESSURE:   'Financial Pressure',
}

const LANG_LABELS: Record<string, string> = {
  hi: '🇮🇳 Hindi',
  bn: '🇧🇩 Bengali',
  en: '🇬🇧 English',
}

function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return m > 0 ? `${m}m ${s}s` : `${s}s`
}

function formatTime(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  })
}

function riskColor(score: number): string {
  if (score < 0.35) return '#10b981'
  if (score < 0.55) return '#f59e0b'
  if (score < 0.72) return '#f97316'
  return '#ef4444'
}

export function CallCard({ call, compact = false }: Props) {
  const color = useMemo(() => riskColor(call.peakRiskScore), [call.peakRiskScore])
  const pct = Math.round(call.peakRiskScore * 100)

  return (
    <div
      style={{
        background: '#0f0f0f',
        border: `1px solid ${call.alertTriggered ? color + '30' : 'rgba(255,255,255,0.06)'}`,
        borderRadius: 16,
        padding: compact ? '14px 18px' : '18px 24px',
        display: 'flex',
        gap: 16,
        alignItems: 'flex-start',
        transition: 'all 0.3s ease',
        cursor: 'default',
        position: 'relative',
        overflow: 'hidden',
      }}
      onMouseEnter={e => {
        ;(e.currentTarget as HTMLElement).style.background = '#141414'
      }}
      onMouseLeave={e => {
        ;(e.currentTarget as HTMLElement).style.background = '#0f0f0f'
      }}
    >
      {/* Left accent strip for high-risk calls */}
      {call.alertTriggered && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            bottom: 0,
            width: 3,
            background: `linear-gradient(180deg, ${color}, ${color}88)`,
            borderRadius: '3px 0 0 3px',
          }}
        />
      )}

      {/* Icon */}
      <div
        style={{
          width: 40,
          height: 40,
          borderRadius: 12,
          background: call.alertTriggered ? `${color}18` : 'rgba(255,255,255,0.05)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
        }}
      >
        {call.alertTriggered ? (
          <AlertTriangle size={18} color={color} />
        ) : (
          <Shield size={18} color="#10b981" />
        )}
      </div>

      {/* Content */}
      <div style={{ flex: 1, minWidth: 0 }}>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            marginBottom: 6,
            flexWrap: 'wrap',
          }}
        >
          <span style={{ fontSize: 13, fontWeight: 600, color: '#f5f5f5' }}>
            {formatTime(call.callTimestamp)}
          </span>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 4,
              fontSize: 11,
              color: 'rgba(255,255,255,0.35)',
            }}
          >
            <Phone size={10} />
            {formatDuration(call.durationSeconds)}
          </div>
          {call.detectedLanguage && (
            <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.35)' }}>
              {LANG_LABELS[call.detectedLanguage] || call.detectedLanguage}
            </span>
          )}
        </div>

        {/* Signal badges */}
        {call.primarySignals && call.primarySignals.length > 0 && (
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 8 }}>
            {call.primarySignals.map((sig) => (
              <span
                key={sig}
                style={{
                  fontSize: 10,
                  fontWeight: 600,
                  padding: '3px 10px',
                  borderRadius: 100,
                  background: `${SIGNAL_COLORS[sig] || '#6b7280'}18`,
                  color: SIGNAL_COLORS[sig] || '#9ca3af',
                  border: `1px solid ${SIGNAL_COLORS[sig] || '#6b7280'}35`,
                  letterSpacing: '0.04em',
                  textTransform: 'uppercase',
                }}
              >
                {SIGNAL_LABELS[sig] || sig}
              </span>
            ))}
          </div>
        )}

        {/* Confidence bars */}
        {!compact && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <ConfBar
              label="Deepfake"
              value={call.deepfakeConfidence || 0}
              color="#8b5cf6"
            />
          </div>
        )}

        {call.transcriptSummary && !compact && (
          <div
            style={{
              marginTop: 8,
              fontSize: 11,
              color: 'rgba(255,255,255,0.3)',
              fontStyle: 'italic',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            "{call.transcriptSummary}"
          </div>
        )}
      </div>

      {/* Risk score */}
      <div style={{ textAlign: 'right', flexShrink: 0 }}>
        <div style={{ fontSize: 24, fontWeight: 800, color, lineHeight: 1 }}>
          {pct}%
        </div>
        <div style={{ fontSize: 10, color: 'rgba(255,255,255,0.35)', marginTop: 2 }}>
          risk score
        </div>
        {call.alertTriggered && (
          <div
            style={{
              marginTop: 4,
              fontSize: 9,
              fontWeight: 700,
              color: '#ef4444',
              letterSpacing: '0.08em',
              textTransform: 'uppercase',
            }}
          >
            ● ALERTED
          </div>
        )}
      </div>
    </div>
  )
}

function ConfBar({
  label,
  value,
  color,
}: {
  label: string
  value: number
  color: string
}) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <span
        style={{
          fontSize: 10,
          color: 'rgba(255,255,255,0.3)',
          width: 56,
          textAlign: 'right',
          flexShrink: 0,
        }}
      >
        {label}
      </span>
      <div
        style={{
          flex: 1,
          height: 4,
          background: 'rgba(255,255,255,0.06)',
          borderRadius: 2,
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            width: `${Math.round(value * 100)}%`,
            height: '100%',
            background: color,
            borderRadius: 2,
            transition: 'width 0.8s ease',
          }}
        />
      </div>
      <span
        style={{
          fontSize: 10,
          color: 'rgba(255,255,255,0.4)',
          width: 30,
          flexShrink: 0,
          fontFamily: "'JetBrains Mono', monospace",
        }}
      >
        {Math.round(value * 100)}%
      </span>
    </div>
  )
}
