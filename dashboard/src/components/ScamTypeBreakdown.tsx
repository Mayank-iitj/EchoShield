import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts'

interface Props {
  data?: Record<string, number>
}

const DEFAULT_DATA = {
  OTP_REQUEST: 31,
  URGENCY: 24,
  IMPERSONATION: 22,
  FINANCIAL_PRESSURE: 15,
  SAFE: 8,
}

const COLORS: Record<string, string> = {
  OTP_REQUEST:          '#ef4444',
  URGENCY:              '#f97316',
  IMPERSONATION:        '#8b5cf6',
  FINANCIAL_PRESSURE:   '#ec4899',
  SAFE:                 '#10b981',
}

const LABELS: Record<string, string> = {
  OTP_REQUEST:          'OTP Request',
  URGENCY:              'Urgency',
  IMPERSONATION:        'Impersonation',
  FINANCIAL_PRESSURE:   'Financial Pressure',
  SAFE:                 'Safe',
}

export function ScamTypeBreakdown({ data = DEFAULT_DATA }: Props) {
  const chartData = Object.entries(data).map(([key, value]) => ({
    name: LABELS[key] || key,
    value,
    key,
  }))

  return (
    <div style={{ width: '100%', height: 280 }}>
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={chartData}
            cx="50%"
            cy="45%"
            innerRadius={55}
            outerRadius={95}
            paddingAngle={3}
            dataKey="value"
          >
            {chartData.map((entry) => (
              <Cell
                key={entry.key}
                fill={COLORS[entry.key] || '#6b7280'}
                stroke="transparent"
                style={{ filter: `drop-shadow(0 0 8px ${COLORS[entry.key] || '#6b7280'}55)` }}
              />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              background: '#0f0f0f',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: 12,
              color: '#f5f5f5',
              fontSize: 12,
            }}
            formatter={(value) => [`${Number(value)} calls`, '']}
          />
          <Legend
            iconType="circle"
            iconSize={8}
            formatter={(value) => (
              <span style={{ color: 'rgba(255,255,255,0.5)', fontSize: 11 }}>{value}</span>
            )}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}
