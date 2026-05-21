'use client';

import React, { useEffect, useState, useRef } from 'react';
import { 
  Shield, 
  ShieldAlert, 
  ShieldCheck, 
  Activity, 
  Phone, 
  AlertTriangle,
  Clock,
  Globe,
  Database,
  Lock
} from 'lucide-react';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell
} from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '@/lib/utils';
import axios from 'axios';

const API_BASE = '/api';
const WS_BASE = '/ws';

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null);
  const [liveThreats, setLiveThreats] = useState<any[]>([]);
  const [realtimeLogs, setRealtimeLogs] = useState<any[]>([]);
  const [connected, setConnected] = useState(false);
  const [activeCall, setActiveCall] = useState<any>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    fetchStats();
    connectWebSocket(); // Auto-connect on mount
    const interval = setInterval(fetchStats, 10000);
    return () => {
      clearInterval(interval);
      if (wsRef.current) wsRef.current.close();
    };
  }, []);

  const fetchStats = async () => {
    try {
      const res = await axios.get(`${API_BASE}/reports/stats`);
      setStats(res.data);
    } catch (err: any) {
      console.error('Failed to fetch stats', err.message);
      if (!stats) {
        setStats({
          total_calls: 0,
          scams_detected: 0,
          scam_db_size: 0,
          weekly_trend: []
        });
      }
    }
  };

  const connectWebSocket = (deviceId: string = 'WEB_DASHBOARD') => {
    if (wsRef.current) wsRef.current.close();
    
    // WebSockets need direct backend URL since Next.js proxy doesn't handle them easily
    const wsBase = process.env.NEXT_PUBLIC_WS_URL || 'ws://127.0.0.1:8000';
    const wsUrl = `${wsBase}/stream/ws/${deviceId}`;
    
    const ws = new WebSocket(wsUrl);
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      // Add to real-time logs
      setRealtimeLogs(prev => [{
        time: new Date().toLocaleTimeString(),
        ...data
      }, ...prev].slice(0, 50));

      if (data.verdict) {
        setLiveThreats(prev => [data, ...prev].slice(0, 10));
        setActiveCall(data);
        // Refresh stats if a threat was detected
        if (data.verdict !== 'SAFE') fetchStats();
      }
    };
    wsRef.current = ws;
  };

  const getVerdictColor = (verdict: string) => {
    switch (verdict) {
      case 'MALICIOUS': return 'text-red-500 bg-red-500/10 border-red-500/20';
      case 'SUSPICIOUS': return 'text-amber-500 bg-amber-500/10 border-amber-500/20';
      default: return 'text-emerald-500 bg-emerald-500/10 border-emerald-500/20';
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-zinc-100 p-6 md:p-10 font-sans selection:bg-indigo-500/30">
      {/* Header */}
      <header className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-10">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
            <div className="p-2 bg-indigo-600 rounded-xl shadow-lg shadow-indigo-500/20">
              <Shield className="w-8 h-8 text-white" />
            </div>
            EchoShield <span className="text-indigo-500">Live</span>
          </h1>
          <p className="text-zinc-500 mt-1">AI-Powered Vishing & Scam Detection Hub</p>
        </div>
        
        <div className="flex items-center gap-3 bg-zinc-900/50 p-1.5 rounded-full border border-zinc-800">
          <div className={cn(
            "w-2.5 h-2.5 rounded-full animate-pulse ml-3",
            connected ? "bg-emerald-500" : "bg-red-500"
          )} />
          <span className="text-sm font-medium pr-4">
            {connected ? 'Live Sync Active' : 'Offline'}
          </span>
          <button 
            onClick={() => connectWebSocket()}
            className="px-4 py-1.5 bg-zinc-800 hover:bg-zinc-700 rounded-full text-xs font-semibold transition-colors"
          >
            Reconnect
          </button>
        </div>
      </header>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Column: Stats & Analytics */}
        <div className="lg:col-span-2 space-y-6">
          
          {/* Stats Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <StatCard 
              label="Total Calls Scanned" 
              value={stats?.total_calls || 0} 
              icon={<Activity className="w-5 h-5 text-indigo-400" />}
              color="indigo"
            />
            <StatCard 
              label="Scams Blocked" 
              value={stats?.scams_detected || 0} 
              icon={<ShieldAlert className="w-5 h-5 text-red-400" />}
              color="red"
            />
            <StatCard 
              label="Database Size" 
              value={stats?.scam_db_size || 0} 
              icon={<Database className="w-5 h-5 text-emerald-400" />}
              color="emerald"
            />
          </div>

          {/* Activity Chart */}
          <div className="bg-zinc-900/50 border border-zinc-800 rounded-3xl p-6">
            <h3 className="text-lg font-semibold mb-6 flex items-center gap-2">
              <Clock className="w-5 h-5 text-zinc-500" />
              Threat Landscape (Weekly)
            </h3>
            <div className="h-[300px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={stats?.weekly_trend || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1f1f1f" vertical={false} />
                  <XAxis dataKey="day" stroke="#52525b" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke="#52525b" fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '12px' }}
                    itemStyle={{ color: '#818cf8' }}
                  />
                  <Line 
                    type="monotone" 
                    dataKey="count" 
                    stroke="#6366f1" 
                    strokeWidth={3} 
                    dot={{ fill: '#6366f1', strokeWidth: 2, r: 4 }}
                    activeDot={{ r: 6, strokeWidth: 0 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Recent Threats Table */}
          <div className="bg-zinc-900/50 border border-zinc-800 rounded-3xl overflow-hidden">
            <div className="p-6 border-b border-zinc-800 flex justify-between items-center">
              <h3 className="text-lg font-semibold">Live Threat Stream</h3>
              <div className="text-xs text-zinc-500 uppercase tracking-wider font-bold">Latest 10 Signals</div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="text-zinc-500 text-xs uppercase font-bold border-b border-zinc-800">
                    <th className="px-6 py-4">Verdict</th>
                    <th className="px-6 py-4">Threat Category</th>
                    <th className="px-6 py-4">Language</th>
                    <th className="px-6 py-4 text-right">Confidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/50">
                  <AnimatePresence initial={false}>
                    {liveThreats.map((threat, i) => (
                      <motion.tr 
                        key={i}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        className="hover:bg-zinc-800/30 transition-colors group"
                      >
                        <td className="px-6 py-4">
                          <span className={cn(
                            "px-2.5 py-1 rounded-full text-[10px] font-black uppercase border tracking-tighter",
                            getVerdictColor(threat.verdict)
                          )}>
                            {threat.verdict}
                          </span>
                        </td>
                        <td className="px-6 py-4 font-medium text-sm text-zinc-300">
                          {threat.threat_category?.replace('_', ' ') || 'GENERAL SCAM'}
                        </td>
                        <td className="px-6 py-4 text-sm text-zinc-500 flex items-center gap-2">
                          <Globe className="w-3.5 h-3.5" />
                          {threat.language_detected.toUpperCase()}
                        </td>
                        <td className="px-6 py-4 text-right">
                          <div className="inline-flex items-center gap-2">
                            <div className="w-16 h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                              <div 
                                className="h-full bg-indigo-500" 
                                style={{ width: `${threat.confidence * 100}%` }}
                              />
                            </div>
                            <span className="text-xs font-mono text-zinc-400">
                              {(threat.confidence * 100).toFixed(1)}%
                            </span>
                          </div>
                        </td>
                      </motion.tr>
                    ))}
                  </AnimatePresence>
                </tbody>
              </table>
              {liveThreats.length === 0 && (
                <div className="p-10 text-center text-zinc-500 italic">
                  Waiting for live signals...
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Active Analysis & Insights */}
        <div className="space-y-6">
          
          {/* Active Call Insight */}
          <div className={cn(
            "rounded-3xl p-8 border transition-all duration-500 h-full min-h-[500px] flex flex-col",
            activeCall?.verdict === 'MALICIOUS' 
              ? "bg-red-500/5 border-red-500/20 shadow-[0_0_50px_-12px_rgba(239,68,68,0.2)]" 
              : "bg-zinc-900/50 border-zinc-800"
          )}>
            <div className="flex justify-between items-start mb-8">
              <h3 className="text-xl font-bold">Analysis Insight</h3>
              <div className={cn(
                "p-3 rounded-2xl",
                activeCall?.verdict === 'MALICIOUS' ? "bg-red-500 text-white" : "bg-zinc-800 text-zinc-400"
              )}>
                {activeCall?.verdict === 'MALICIOUS' ? <ShieldAlert className="w-6 h-6" /> : <Phone className="w-6 h-6" />}
              </div>
            </div>

            {activeCall ? (
              <div className="flex-1 flex flex-col space-y-8">
                <div>
                  <div className="text-xs text-zinc-500 font-bold uppercase tracking-widest mb-3">Live Transcript Snippet</div>
                  <div className="bg-black/40 rounded-2xl p-5 border border-white/5 text-sm leading-relaxed italic text-zinc-300">
                    "{activeCall.transcript}"
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="text-xs text-zinc-500 font-bold uppercase tracking-widest">Component Analysis</div>
                  <InsightMetric label="NLP Threat Intent" value={activeCall.component_scores.intent_threat} color="bg-indigo-500" />
                  <InsightMetric label="Acoustic Deepfake" value={activeCall.component_scores.audio_deepfake} color="bg-rose-500" />
                  <InsightMetric label="Impersonation Signal" value={activeCall.component_scores.impersonation} color="bg-amber-500" />
                </div>

                <div className="pt-4 mt-auto">
                  <div className="text-xs text-zinc-500 font-bold uppercase tracking-widest mb-3">System Explanation</div>
                  <p className="text-sm text-zinc-400 leading-relaxed">
                    {activeCall.explanation}
                  </p>
                </div>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center space-y-4">
                <div className="w-16 h-16 rounded-full bg-zinc-800 flex items-center justify-center animate-pulse">
                  <Phone className="w-8 h-8 text-zinc-600" />
                </div>
                <div>
                  <h4 className="font-bold text-zinc-400">No Active Stream</h4>
                  <p className="text-xs text-zinc-600 max-w-[200px] mt-1">Connect your device to see real-time analysis insights</p>
                </div>
              </div>
            )}
          </div>

          {/* Security Banner */}
          <div className="bg-indigo-600/10 border border-indigo-500/20 rounded-3xl p-6 relative overflow-hidden group">
            <Lock className="absolute -right-4 -bottom-4 w-24 h-24 text-indigo-500/5 group-hover:text-indigo-500/10 transition-colors" />
            <h4 className="font-bold text-indigo-400 mb-2">Privacy Protected</h4>
            <p className="text-xs text-zinc-500 leading-relaxed">
              All audio analysis is ephemeral. We only store hashes and risk signatures. No PII is persisted in our global scam database.
            </p>
          </div>
        </div>
      </div>

      {/* Real-time Event Log (Bottom) */}
      <div className="mt-8 bg-zinc-900/30 border border-zinc-800/50 rounded-3xl overflow-hidden">
        <div className="p-4 border-b border-zinc-800/50 flex items-center justify-between">
          <h3 className="text-sm font-bold uppercase tracking-widest text-zinc-500">Real-time Event Log (System Trace)</h3>
          <div className="flex items-center gap-2">
            <span className="text-[10px] text-zinc-600">AUTO-SCROLLING ACTIVE</span>
            <div className="w-1 h-1 rounded-full bg-emerald-500" />
          </div>
        </div>
        <div className="h-64 overflow-y-auto font-mono text-[11px] p-4 space-y-1 bg-black/20">
          <AnimatePresence initial={false}>
            {realtimeLogs.map((log, i) => (
              <motion.div 
                key={i}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                className="flex gap-4 border-b border-white/5 py-1 hover:bg-white/5 transition-colors"
              >
                <span className="text-zinc-600 shrink-0">[{log.time}]</span>
                <span className="text-indigo-400 shrink-0">DEVICE:{log.device_id || 'UNKNOWN'}</span>
                <span className={cn(
                  "shrink-0",
                  log.verdict === 'MALICIOUS' ? "text-red-500" : 
                  log.verdict === 'SUSPICIOUS' ? "text-amber-500" : 
                  "text-emerald-500"
                )}>
                  [{log.verdict || 'EVENT'}]
                </span>
                <span className="text-zinc-400 truncate">
                  {log.transcript ? `"${log.transcript.slice(0, 100)}..."` : log.error ? `ERROR: ${log.error}` : 'System pulse check...'}
                </span>
              </motion.div>
            ))}
          </AnimatePresence>
          {realtimeLogs.length === 0 && (
            <div className="text-zinc-700 italic">No events recorded in current session. Start a test to see system logs.</div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, icon, color }: any) {
  const colorMap: any = {
    indigo: 'from-indigo-500/20 to-indigo-500/0 border-indigo-500/20',
    red: 'from-red-500/20 to-red-500/0 border-red-500/20',
    emerald: 'from-emerald-500/20 to-emerald-500/0 border-emerald-500/20',
  };

  return (
    <div className={cn(
      "bg-zinc-900/50 border rounded-3xl p-6 bg-gradient-to-br transition-all hover:scale-[1.02]",
      colorMap[color]
    )}>
      <div className="mb-4">{icon}</div>
      <div className="text-3xl font-bold tracking-tight">{value.toLocaleString()}</div>
      <div className="text-xs text-zinc-500 font-bold uppercase tracking-widest mt-1">{label}</div>
    </div>
  );
}

function InsightMetric({ label, value, color }: any) {
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between text-[10px] font-bold uppercase tracking-tighter">
        <span className="text-zinc-500">{label}</span>
        <span className="text-zinc-300">{(value * 100).toFixed(0)}%</span>
      </div>
      <div className="h-1.5 w-full bg-zinc-800 rounded-full overflow-hidden">
        <motion.div 
          initial={{ width: 0 }}
          animate={{ width: `${value * 100}%` }}
          className={cn("h-full", color)} 
        />
      </div>
    </div>
  );
}
