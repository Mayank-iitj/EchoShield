import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' },
})

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('echoshield_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ─── Mock data fallback for demo when backend is offline ─────────────────────

const MOCK_STATS = {
  totalCallsAnalyzed: 1247,
  scamCallsDetected: 89,
  deepfakeCallsDetected: 34,
  topScamSignal: 'OTP_REQUEST',
  recentAlerts: [
    {
      id: 'c1',
      callTimestamp: new Date(Date.now() - 12 * 60000).toISOString(),
      durationSeconds: 142,
      peakRiskScore: 0.91,
      alertTriggered: true,
      primarySignals: ['OTP_REQUEST', 'IMPERSONATION'],
      deepfakeConfidence: 0.87,
      detectedLanguage: 'hi',
    },
    {
      id: 'c2',
      callTimestamp: new Date(Date.now() - 2 * 3600000).toISOString(),
      durationSeconds: 67,
      peakRiskScore: 0.78,
      alertTriggered: true,
      primarySignals: ['URGENCY', 'FINANCIAL_PRESSURE'],
      deepfakeConfidence: 0.62,
      detectedLanguage: 'en',
    },
    {
      id: 'c3',
      callTimestamp: new Date(Date.now() - 5 * 3600000).toISOString(),
      durationSeconds: 203,
      peakRiskScore: 0.84,
      alertTriggered: true,
      primarySignals: ['IMPERSONATION'],
      deepfakeConfidence: 0.91,
      detectedLanguage: 'hi',
    },
  ],
  weeklyTrend: Array.from({ length: 7 }, (_, i) => ({
    date: new Date(Date.now() - (6 - i) * 86400000).toISOString().split('T')[0],
    scams: Math.floor(Math.random() * 20 + 3),
  })),
}

const MOCK_HISTORY = Array.from({ length: 30 }, (_, i) => ({
  id: `call-${i}`,
  callTimestamp: new Date(Date.now() - i * 3600000 * 2).toISOString(),
  durationSeconds: Math.floor(Math.random() * 300 + 30),
  peakRiskScore: Math.random() * 0.7 + (i < 8 ? 0.3 : 0),
  alertTriggered: i < 8,
  primarySignals: i < 8
    ? [['OTP_REQUEST', 'URGENCY', 'IMPERSONATION', 'FINANCIAL_PRESSURE'][i % 4]]
    : [],
  deepfakeConfidence: Math.random() * 0.5 + (i < 8 ? 0.4 : 0),
  socialEngineeringConfidence: Math.random() * 0.5 + (i < 8 ? 0.3 : 0),
  detectedLanguage: ['hi', 'en', 'bn'][i % 3],
  userReportedAsScam: i < 5 ? true : null,
  transcriptSummary: i < 8 ? 'Caller claimed to be from bank, requested OTP.' : null,
}))

// ─── Core API functions ───────────────────────────────────────────────────────

export const fetchStats = async (deviceId?: string) => {
  try {
    const params = deviceId ? { device_id: deviceId } : {}
    const res = await apiClient.get('/reports/stats', { params })
    return res.data
  } catch {
    return MOCK_STATS
  }
}

export const fetchHistory = async (deviceId = 'DEMO_DEVICE_001') => {
  try {
    const res = await apiClient.get(`/reports/history/${deviceId}`)
    return res.data
  } catch {
    return MOCK_HISTORY
  }
}

export const lookupNumber = async (number: string) => {
  try {
    const res = await apiClient.get('/phonebook/lookup', { params: { number } })
    return res.data
  } catch {
    return { is_known_scammer: false, confidence: 0, report_count: 0, scam_types: [] }
  }
}

// ─── Demo-specific API functions ──────────────────────────────────────────────

export interface DemoCall {
  filename: string
  label: 'real' | 'fake'
  description: string
  expected_signals: string[]
  expected_peak_risk: string
  language: string
  duration_hint: string
  available: boolean
  size_kb: number | null
  stream_url: string
  analyze_url: string
}

export interface WindowResult {
  window_index: number
  timestamp_offset: number
  fused_score: number
  deepfake_prob: number
  nlp_signal: string
  nlp_label_probs: Record<string, number>
  transcript_snippet: string
}

export interface AnalysisResult {
  filename: string
  label: string
  description: string
  analysis_mode: string
  device_id: string
  summary: {
    peak_risk_score: number
    avg_deepfake_confidence: number
    alert_triggered: boolean
    primary_signals: string[]
    language: string
    windows_analyzed: number
    recommended_action: string
  }
  window_results: WindowResult[]
}

export const fetchDemoCalls = async (): Promise<DemoCall[]> => {
  try {
    const res = await apiClient.get('/demo/calls')
    return res.data.calls ?? []
  } catch {
    return []
  }
}

export const analyzeDemoCall = async (filename: string): Promise<AnalysisResult | null> => {
  try {
    const res = await apiClient.post(`/demo/analyze/${filename}`)
    return res.data
  } catch {
    return null
  }
}

export const fetchSeedStatus = async () => {
  try {
    const res = await apiClient.get('/demo/seed-status')
    return res.data
  } catch {
    return { status: 'error', seeded_reports: 0 }
  }
}

export const getAudioStreamUrl = (filename: string): string =>
  `${BASE_URL}/demo/calls/${filename}`
