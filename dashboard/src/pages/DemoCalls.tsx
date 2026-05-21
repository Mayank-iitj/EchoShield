import { useEffect, useRef, useState } from 'react'
import { Bot, Play, Pause, Zap, AlertTriangle, CheckCircle, Loader2, Radio } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from 'recharts'
import {
  fetchDemoCalls, analyzeDemoCall, getAudioStreamUrl,
} from '../api/client'
import type { DemoCall, AnalysisResult, WindowResult } from '../api/client'

import { RiskScoreGauge } from '../components/RiskScoreGauge'

// ─── constants ────────────────────────────────────────────────────────────────

const SIGNAL_COLORS: Record<string, string> = {
  OTP_REQUEST:         '#ef4444',
  IMPERSONATION:       '#f97316',
  FINANCIAL_PRESSURE:  '#f59e0b',
  URGENCY:             '#eab308',
  SAFE:                '#10b981',
}

const ACTION_META: Record<string, { color: string; label: string }> = {
  emergency: { color: '#ef4444', label: 'EMERGENCY — Block Now' },
  alert:     { color: '#f97316', label: 'HIGH RISK — Alert Triggered' },
  warn:      { color: '#f59e0b', label: 'MODERATE — Monitor Closely' },
  monitor:   { color: '#10b981', label: 'LOW RISK — Safe' },
}

const LANG_LABEL: Record<string, string> = { en: 'English', hi: 'Hindi', bn: 'Bengali' }

// ─── sub-components ───────────────────────────────────────────────────────────

function CallBadge({ label }: { label: string }) {
  const isScam = label === 'fake'
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      padding: '2px 10px', borderRadius: 20, fontSize: 10, fontWeight: 700,
      letterSpacing: '0.06em', textTransform: 'uppercase' as const,
      background: isScam ? 'rgba(239,68,68,0.12)' : 'rgba(16,185,129,0.12)',
      color: isScam ? '#f87171' : '#34d399',
      border: `1px solid ${isScam ? 'rgba(239,68,68,0.25)' : 'rgba(16,185,129,0.25)'}`,
    }}>
      {isScam ? '⚠ Scam' : '✓ Safe'}
    </span>
  )
}

function SignalPill({ signal }: { signal: string }) {
  const color = SIGNAL_COLORS[signal] ?? '#6b7280'
  return (
    <span style={{
      padding: '2px 8px', borderRadius: 12, fontSize: 10, fontWeight: 600,
      background: `${color}18`, color, border: `1px solid ${color}35`,
    }}>{signal.replace('_', ' ')}</span>
  )
}

function WindowRow({ w, active }: { w: WindowResult; active: boolean }) {
  const color = w.fused_score >= 0.72 ? '#ef4444' : w.fused_score >= 0.5 ? '#f59e0b' : '#10b981'
  return (
    <div style={{
      display: 'grid', gridTemplateColumns: '40px 64px 1fr 80px 80px',
      gap: 12, alignItems: 'center', padding: '8px 14px', borderRadius: 8,
      background: active ? 'rgba(255,77,45,0.08)' : 'transparent',
      border: `1px solid ${active ? 'rgba(255,77,45,0.2)' : 'transparent'}`,
      transition: 'all 0.3s ease',
    }}>
      <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.35)', fontVariantNumeric: 'tabular-nums' }}>
        {w.timestamp_offset.toFixed(0)}s
      </span>
      <div style={{ height: 4, borderRadius: 2, background: 'rgba(255,255,255,0.08)', overflow: 'hidden' }}>
        <div style={{ width: `${w.fused_score * 100}%`, height: '100%', background: color, borderRadius: 2, transition: 'width 0.6s ease' }} />
      </div>
      <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.55)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
        {w.transcript_snippet || '—'}
      </span>
      <SignalPill signal={w.nlp_signal} />
      <span style={{ fontSize: 12, fontWeight: 700, color, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
        {(w.fused_score * 100).toFixed(0)}%
      </span>
    </div>
  )
}

// ─── main component ───────────────────────────────────────────────────────────

export function DemoCalls() {
  const [calls, setCalls] = useState<DemoCall[]>([])
  const [selected, setSelected] = useState<DemoCall | null>(null)
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [loadingCalls, setLoadingCalls] = useState(true)
  const [playing, setPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [activeWindow, setActiveWindow] = useState<number>(-1)
  const audioRef = useRef<HTMLAudioElement>(null)

  useEffect(() => {
    fetchDemoCalls().then(data => { setCalls(data); setLoadingCalls(false) })
  }, [])

  // Sync active window to audio playhead
  useEffect(() => {
    if (!analysis || currentTime === 0) return
    const idx = analysis.window_results.findIndex(
      w => currentTime >= w.timestamp_offset && currentTime < w.timestamp_offset + 3
    )
    setActiveWindow(idx)
  }, [currentTime, analysis])

  const handleSelect = (call: DemoCall) => {
    setSelected(call)
    setAnalysis(null)
    setPlaying(false)
    setCurrentTime(0)
    setActiveWindow(-1)
    if (audioRef.current) { audioRef.current.pause(); audioRef.current.load() }
  }

  const handleAnalyze = async () => {
    if (!selected) return
    setAnalyzing(true)
    const result = await analyzeDemoCall(selected.filename)
    setAnalysis(result)
    setAnalyzing(false)
  }

  const togglePlay = () => {
    const a = audioRef.current
    if (!a) return
    if (playing) { a.pause(); setPlaying(false) } else { a.play(); setPlaying(true) }
  }

  const ttStyle = { background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 12, color: '#f5f5f5', fontSize: 11 }

  // ─── left panel: call list ─────────────────────────────────────────────────
  const CallList = () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      {loadingCalls
        ? <div style={{ color: 'rgba(255,255,255,0.35)', fontSize: 13, padding: '40px 0', textAlign: 'center' }}>Loading recordings…</div>
        : calls.length === 0
        ? (
          <div style={{ color: 'rgba(255,255,255,0.35)', fontSize: 13, padding: '40px 16px', textAlign: 'center', lineHeight: 1.7 }}>
            No demo recordings found.<br />
            <code style={{ fontSize: 11, color: '#ff7d4e' }}>python scripts/generate_demo_audio.py</code>
          </div>
        )
        : calls.map(call => (
          <button
            key={call.filename}
            id={`demo-call-${call.filename}`}
            onClick={() => handleSelect(call)}
            style={{
              width: '100%', textAlign: 'left', background: selected?.filename === call.filename
                ? 'rgba(255,77,45,0.1)' : 'rgba(255,255,255,0.02)',
              border: `1px solid ${selected?.filename === call.filename ? 'rgba(255,77,45,0.3)' : 'rgba(255,255,255,0.06)'}`,
              borderRadius: 14, padding: '14px 16px', cursor: 'pointer',
              transition: 'all 0.3s ease',
              fontFamily: 'Outfit',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8, marginBottom: 6 }}>
              <span style={{ fontSize: 13, fontWeight: 600, color: '#f5f5f5', lineHeight: 1.4 }}>{call.description}</span>
              <CallBadge label={call.label} />
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
              <span style={{ fontSize: 10, color: 'rgba(255,255,255,0.35)' }}>{call.duration_hint}</span>
              <span style={{ fontSize: 10, color: 'rgba(255,255,255,0.2)' }}>·</span>
              <span style={{ fontSize: 10, color: 'rgba(255,255,255,0.35)' }}>{LANG_LABEL[call.language] ?? call.language}</span>
              {call.expected_signals.map(s => <SignalPill key={s} signal={s} />)}
            </div>
          </button>
        ))
      }
    </div>
  )

  // ─── right panel: player + analysis ───────────────────────────────────────
  const RightPanel = () => {
    if (!selected) return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '60vh', gap: 16, color: 'rgba(255,255,255,0.2)' }}>
        <Radio size={48} strokeWidth={1} color="rgba(255,255,255,0.15)" />
        <p style={{ fontSize: 13, margin: 0 }}>Select a recording to begin</p>
      </div>
    )

    const actionMeta = analysis ? (ACTION_META[analysis.summary.recommended_action] ?? ACTION_META.monitor) : null
    const peakRisk = analysis?.summary.peak_risk_score ?? 0

    const chartData = analysis?.window_results.map(w => ({
      t: `${w.timestamp_offset.toFixed(0)}s`,
      risk: Math.round(w.fused_score * 100),
      deepfake: Math.round(w.deepfake_prob * 100),
    })) ?? []

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>

        {/* Player Card */}
        <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: '24px 28px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
            <div>
              <div style={{ fontSize: 15, fontWeight: 700, color: '#f5f5f5', marginBottom: 4 }}>{selected.description}</div>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <CallBadge label={selected.label} />
                <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.35)' }}>{selected.size_kb ? `${selected.size_kb} KB` : ''} · {selected.duration_hint} · {LANG_LABEL[selected.language]}</span>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
              {selected.expected_signals.map(s => <SignalPill key={s} signal={s} />)}
            </div>
          </div>

          {/* Native audio element (hidden) */}
          <audio
            ref={audioRef}
            src={getAudioStreamUrl(selected.filename)}
            onTimeUpdate={() => setCurrentTime(audioRef.current?.currentTime ?? 0)}
            onLoadedMetadata={() => setDuration(audioRef.current?.duration ?? 0)}
            onEnded={() => setPlaying(false)}
            preload="metadata"
          />

          {/* Custom player UI */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <button
              id="demo-play-pause"
              onClick={togglePlay}
              style={{
                width: 44, height: 44, borderRadius: '50%', border: 'none', cursor: 'pointer',
                background: 'linear-gradient(135deg, #ff4d2d, #ff7d4e)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                boxShadow: playing ? '0 0 24px rgba(255,77,45,0.4)' : 'none',
                transition: 'box-shadow 0.3s ease', flexShrink: 0,
              }}
            >
              {playing ? <Pause size={18} color="white" /> : <Play size={18} color="white" />}
            </button>

            {/* Seek bar */}
            <div style={{ flex: 1, position: 'relative', height: 4, background: 'rgba(255,255,255,0.08)', borderRadius: 2, cursor: 'pointer' }}
              onClick={e => {
                const rect = e.currentTarget.getBoundingClientRect()
                const ratio = (e.clientX - rect.left) / rect.width
                if (audioRef.current) { audioRef.current.currentTime = ratio * duration }
              }}
            >
              <div style={{
                position: 'absolute', left: 0, top: 0, height: '100%', borderRadius: 2,
                width: duration > 0 ? `${(currentTime / duration) * 100}%` : '0%',
                background: 'linear-gradient(90deg, #ff4d2d, #ff7d4e)',
                transition: 'width 0.1s linear',
              }} />
              {/* Window markers */}
              {analysis?.window_results.map(w => (
                <div key={w.window_index} style={{
                  position: 'absolute', top: -3, width: 3, height: 10, borderRadius: 1,
                  left: duration > 0 ? `${(w.timestamp_offset / duration) * 100}%` : '0',
                  background: SIGNAL_COLORS[w.nlp_signal] ?? '#6b7280',
                  opacity: 0.8,
                }} />
              ))}
            </div>

            <span style={{ fontSize: 11, color: 'rgba(255,255,255,0.4)', fontVariantNumeric: 'tabular-nums', flexShrink: 0 }}>
              {Math.floor(currentTime)}s / {Math.floor(duration)}s
            </span>
          </div>

          {/* Analyze button */}
          <button
            id="demo-analyze-btn"
            onClick={handleAnalyze}
            disabled={analyzing}
            style={{
              marginTop: 16, width: '100%', padding: '12px 0', borderRadius: 14, border: 'none', cursor: analyzing ? 'not-allowed' : 'pointer',
              background: analyzing ? 'rgba(255,77,45,0.25)' : 'linear-gradient(135deg, #ff4d2d, #ff7d4e)',
              color: 'white', fontWeight: 700, fontSize: 13, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8,
              transition: 'all 0.3s ease', fontFamily: 'Outfit',
            }}
          >
            {analyzing
              ? <><Loader2 size={15} style={{ animation: 'spin 0.8s linear infinite' }} /> Analyzing…</>
              : <><Bot size={15} /> Run AI Analysis</>
            }
          </button>
        </div>

        {/* Analysis Results */}
        {analysis && (
          <>
            {/* Summary bar */}
            <div style={{
              display: 'flex', alignItems: 'center', gap: 16, padding: '14px 20px', borderRadius: 14,
              background: `${actionMeta!.color}18`, border: `1px solid ${actionMeta!.color}44`,
            }}>
              {analysis.summary.alert_triggered
                ? <AlertTriangle size={20} color={actionMeta!.color} />
                : <CheckCircle size={20} color="#10b981" />}
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, fontWeight: 700, color: actionMeta!.color }}>{actionMeta!.label}</div>
                <div style={{ fontSize: 11, color: 'rgba(255,255,255,0.45)', marginTop: 2 }}>
                  Mode: {analysis.analysis_mode} · {analysis.summary.windows_analyzed} windows · {LANG_LABEL[analysis.summary.language]}
                </div>
              </div>
              <div style={{ display: 'flex', gap: 6 }}>
                {analysis.summary.primary_signals.map(s => <SignalPill key={s} signal={s} />)}
              </div>
            </div>

            {/* Metrics row */}
            <div style={{ display: 'grid', gridTemplateColumns: '200px 1fr', gap: 20, alignItems: 'start' }}>
              <RiskScoreGauge score={peakRisk} size={180} label="Peak Risk" />
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {[
                  { label: 'Peak Risk Score', value: `${(peakRisk * 100).toFixed(1)}%`, color: peakRisk >= 0.72 ? '#ef4444' : '#10b981' },
                  { label: 'Avg Deepfake Confidence', value: `${(analysis.summary.avg_deepfake_confidence * 100).toFixed(1)}%`, color: '#8b5cf6' },
                  { label: 'Windows Analyzed', value: `${analysis.summary.windows_analyzed}`, color: '#ff4d2d' },
                ].map(m => (
                  <div key={m.label} style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 14, padding: '14px 18px' }}>
                    <div style={{ fontSize: 11, color: 'rgba(255,255,255,0.4)', marginBottom: 4 }}>{m.label}</div>
                    <div style={{ fontSize: 24, fontWeight: 800, color: m.color }}>{m.value}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Risk timeline chart */}
            <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: '20px 24px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
                <Zap size={14} color="#ff4d2d" />
                <span style={{ fontSize: 13, fontWeight: 600, color: '#f5f5f5' }}>Risk & Deepfake Score per Window</span>
              </div>
              <ResponsiveContainer width="100%" height={160}>
                <BarChart data={chartData} barGap={2} barCategoryGap="30%">
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                  <XAxis dataKey="t" tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 10 }} axisLine={false} tickLine={false} unit="%" />
                  <Tooltip contentStyle={ttStyle} formatter={(v) => `${Number(v)}%`} />
                  <Bar dataKey="risk" name="Risk" radius={[3,3,0,0]}>
                    {chartData.map((d, i) => <Cell key={i} fill={d.risk >= 72 ? '#ef4444' : d.risk >= 55 ? '#f59e0b' : '#10b981'} />)}
                  </Bar>
                  <Bar dataKey="deepfake" name="Deepfake" fill="#8b5cf630" radius={[3,3,0,0]}>
                    {chartData.map((_, i) => <Cell key={i} fill="rgba(139,92,246,0.5)" />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Window-by-window breakdown */}
            <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: '20px 24px' }}>
              <div style={{ fontSize: 13, fontWeight: 600, color: '#f5f5f5', marginBottom: 10 }}>
                Window-by-Window Breakdown
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '40px 64px 1fr 80px 80px', gap: 12, padding: '0 14px 8px', borderBottom: '1px solid rgba(255,255,255,0.05)', marginBottom: 6 }}>
                {['Time', 'Risk Bar', 'Transcript', 'Signal', 'Score'].map(h => (
                  <span key={h} style={{ fontSize: 10, color: 'rgba(255,255,255,0.3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{h}</span>
                ))}
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                {analysis.window_results.map((w, i) => (
                  <WindowRow key={i} w={w} active={i === activeWindow} />
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    )
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      {/* Page header */}
      <div>
        <h1 style={{ fontSize: 42, fontWeight: 800, color: '#f5f5f5', letterSpacing: '-0.03em', margin: 0 }}>Demo Recordings</h1>
        <p style={{ fontFamily: "'Instrument Serif', serif", fontStyle: 'italic', fontSize: 16, color: 'rgba(255,255,255,0.35)', margin: '4px 0 0' }}>
          Play synthetic call recordings and run live AI analysis — no Android device required
        </p>
      </div>

      {/* Two-column layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '340px 1fr', gap: 28, alignItems: 'start' }}>
        {/* Left: call list */}
        <div style={{ background: '#0f0f0f', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 20, padding: 20 }}>
          <div style={{ fontSize: 11, fontWeight: 600, color: 'rgba(255,255,255,0.3)', letterSpacing: '0.08em', textTransform: 'uppercase', marginBottom: 12 }}>
            {calls.length} Recordings
          </div>
          <CallList />
        </div>

        {/* Right: player + results */}
        <div>
          <RightPanel />
        </div>
      </div>
    </div>
  )
}
