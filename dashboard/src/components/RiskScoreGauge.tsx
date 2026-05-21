import { useMemo } from 'react'

interface Props {
  score: number // 0.0 – 1.0
  size?: number
  animated?: boolean
  label?: string
}

export function RiskScoreGauge({ score, size = 160, animated = true, label }: Props) {
  const clampedScore = Math.max(0, Math.min(1, score))
  const percentage = Math.round(clampedScore * 100)

  const color = useMemo(() => {
    if (clampedScore < 0.35) return '#10b981' // green
    if (clampedScore < 0.55) return '#f59e0b' // amber
    if (clampedScore < 0.72) return '#f97316' // orange
    return '#ef4444'                            // red
  }, [clampedScore])

  const bgColor = useMemo(() => {
    if (clampedScore < 0.35) return 'rgba(16,185,129,0.12)'
    if (clampedScore < 0.55) return 'rgba(245,158,11,0.12)'
    if (clampedScore < 0.72) return 'rgba(249,115,22,0.12)'
    return 'rgba(239,68,68,0.12)'
  }, [clampedScore])

  const riskLabel = useMemo(() => {
    if (clampedScore < 0.35) return 'Safe'
    if (clampedScore < 0.55) return 'Caution'
    if (clampedScore < 0.72) return 'High Risk'
    return 'SCAM ALERT'
  }, [clampedScore])

  // SVG arc calculations
  const cx = size / 2
  const cy = size / 2
  const radius = (size - 24) / 2
  const circumference = Math.PI * radius  // half circle
  const strokeDashoffset = circumference * (1 - clampedScore)

  // Arc start/end for a 180-degree gauge (bottom semicircle)
  const startX = cx - radius
  const startY = cy
  const endX = cx + radius
  const endY = cy

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '8px',
      }}
    >
      <div
        style={{
          position: 'relative',
          width: size,
          height: size / 2 + 20,
          background: bgColor,
          borderRadius: `${size / 2}px ${size / 2}px 8px 8px`,
          padding: '12px',
          border: `1px solid ${color}25`,
        }}
      >
        <svg width={size} height={size / 2 + 8} viewBox={`0 0 ${size} ${size / 2 + 8}`}>
          {/* Background track */}
          <path
            d={`M ${startX} ${cy} A ${radius} ${radius} 0 0 1 ${endX} ${cy}`}
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth={12}
            strokeLinecap="round"
          />
          {/* Score arc */}
          <path
            d={`M ${startX} ${cy} A ${radius} ${radius} 0 0 1 ${endX} ${cy}`}
            fill="none"
            stroke={color}
            strokeWidth={12}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            style={{
              transition: animated ? 'stroke-dashoffset 1s ease, stroke 0.5s ease' : 'none',
              filter: `drop-shadow(0 0 8px ${color}66)`,
            }}
          />
          {/* Center text */}
          <text
            x={cx}
            y={cy - 6}
            textAnchor="middle"
            fill={color}
            fontSize={size * 0.2}
            fontWeight="800"
            fontFamily="'Outfit', sans-serif"
          >
            {percentage}%
          </text>
        </svg>
        <div
          style={{
            position: 'absolute',
            bottom: 8,
            left: 0,
            right: 0,
            textAlign: 'center',
            fontSize: 11,
            fontWeight: 600,
            color: color,
            letterSpacing: '0.06em',
            textTransform: 'uppercase',
          }}
        >
          {riskLabel}
        </div>
      </div>
      {label && (
        <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.4)', textAlign: 'center' }}>
          {label}
        </div>
      )}
    </div>
  )
}
