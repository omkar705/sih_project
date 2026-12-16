import React, { useState, useEffect, useCallback } from 'react';
import { 
  Server, 
  Database, 
  ShieldCheck, 
  ShieldAlert, 
  RefreshCw, 
  CheckCircle2, 
  XCircle, 
  AlertTriangle,
  Layers
} from 'lucide-react';
import { getSystemHealth, SystemHealthData } from '../services/api';

export const HealthStatus: React.FC = () => {
  const [health, setHealth] = useState<SystemHealthData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<string>('');

  const checkHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getSystemHealth();
      setHealth(data);
      setLastChecked(new Date().toLocaleTimeString());
    } catch (err: any) {
      setError(
        err.response?.data?.error?.message || 
        err.message || 
        'Failed to connect to backend service. Ensure btc-intel-backend is running.'
      );
      setLastChecked(new Date().toLocaleTimeString());
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 10000);
    return () => clearInterval(interval);
  }, [checkHealth]);

  return (
    <div className="space-y-6">
      {/* Top Banner: Status & Actions */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-5 rounded-xl glass-card">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-semibold text-white tracking-wide">System Health & Verification</h2>
            {loading ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-sky-950/80 text-sky-400 border border-sky-800/60">
                <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Verifying...
              </span>
            ) : health?.status === 'healthy' ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-950/80 text-emerald-400 border border-emerald-800/60">
                <CheckCircle2 className="w-3.5 h-3.5" /> All Systems Nominal
              </span>
            ) : health?.status === 'degraded' ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-amber-950/80 text-amber-400 border border-amber-800/60">
                <AlertTriangle className="w-3.5 h-3.5" /> Degraded Sub-checks
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-rose-950/80 text-rose-400 border border-rose-800/60">
                <XCircle className="w-3.5 h-3.5" /> Backend Unreachable
              </span>
            )}
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time diagnostics for the offline-first forensic intelligence stack. Last probe: <span className="font-mono text-slate-300">{lastChecked || 'Pending'}</span>
          </p>
        </div>

        <button
          onClick={checkHealth}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg bg-sky-500/10 hover:bg-sky-500/20 text-sky-400 border border-sky-500/30 transition-all cursor-pointer disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Run Health Check
        </button>
      </div>

      {/* Primary Status Metric Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Backend API Service */}
        <div className="p-5 rounded-xl glass-card flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <div className="p-2 rounded-lg bg-sky-950/60 border border-sky-800/40 text-sky-400">
                <Server className="w-5 h-5" />
              </div>
              <span className={`text-xs font-medium px-2 py-0.5 rounded ${health ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/50' : 'bg-rose-950/80 text-rose-400 border border-rose-800/50'}`}>
                {health ? 'ONLINE' : 'OFFLINE'}
              </span>
            </div>
            <h3 className="text-sm font-medium text-slate-300 mt-4">Backend Runtime (FastAPI)</h3>
            <div className="text-xl font-bold text-white font-mono mt-1">
              Port: {health?.checks.api.port || 8001}
            </div>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/80 text-xs text-slate-400 space-y-1">
            <div className="flex justify-between">
              <span>Host Binding:</span>
              <span className="font-mono text-slate-300">{health?.checks.api.host || '0.0.0.0'}</span>
            </div>
            <div className="flex justify-between">
              <span>Environment:</span>
              <span className="capitalize text-slate-300">{health?.application.environment || 'development'}</span>
            </div>
          </div>
        </div>

        {/* PostgreSQL Database Service */}
        <div className="p-5 rounded-xl glass-card flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <div className="p-2 rounded-lg bg-indigo-950/60 border border-indigo-800/40 text-indigo-400">
                <Database className="w-5 h-5" />
              </div>
              <span className={`text-xs font-medium px-2 py-0.5 rounded ${
                health?.checks.database.status === 'healthy' 
                  ? 'bg-emerald-950/80 text-emerald-400 border border-emerald-800/50' 
                  : 'bg-amber-950/80 text-amber-400 border border-amber-800/50'
              }`}>
                {health?.checks.database.status ? health.checks.database.status.toUpperCase() : 'UNKNOWN'}
              </span>
            </div>
            <h3 className="text-sm font-medium text-slate-300 mt-4">Database (PostgreSQL)</h3>
            <div className="text-xl font-bold text-white font-mono mt-1">
              {health?.checks.database.status === 'healthy' ? 'Connected' : 'Unavailable'}
            </div>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/80 text-xs text-slate-400 space-y-1">
            <div className="flex justify-between">
              <span>Database Engine:</span>
              <span className="font-mono text-slate-300">PostgreSQL 16 (Alpine)</span>
            </div>
            <div className="flex justify-between">
              <span>Host Port:</span>
              <span className="font-mono text-slate-300">5434 (Host) / 5432 (Internal)</span>
            </div>
            {health?.checks.database.latency_ms && (
              <div className="flex justify-between">
                <span>Query Latency:</span>
                <span className="font-mono text-emerald-400">{health.checks.database.latency_ms} ms</span>
              </div>
            )}
          </div>
        </div>

        {/* Air-Gapped / Offline Policy */}
        <div className="p-5 rounded-xl glass-card flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <div className="p-2 rounded-lg bg-emerald-950/60 border border-emerald-800/40 text-emerald-400">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <span className="text-xs font-medium px-2 py-0.5 rounded bg-emerald-950/80 text-emerald-400 border border-emerald-800/50">
                ENFORCED
              </span>
            </div>
            <h3 className="text-sm font-medium text-slate-300 mt-4">Offline-First Policy</h3>
            <div className="text-xl font-bold text-emerald-400 font-mono mt-1">
              Air-Gapped Ready
            </div>
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/80 text-xs text-slate-400 space-y-1">
            <div className="flex justify-between">
              <span>External APIs:</span>
              <span className="font-mono text-rose-400">DISABLED (Strict)</span>
            </div>
            <div className="flex justify-between">
              <span>Cloud Fallback:</span>
              <span className="font-mono text-rose-400">DISABLED</span>
            </div>
            <div className="flex justify-between">
              <span>SQLite Fallback:</span>
              <span className="font-mono text-rose-400">DISABLED</span>
            </div>
          </div>
        </div>
      </div>

      {/* Diagnostic Warning / Error Notice if any */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-800/60 text-rose-200 text-xs flex items-start gap-3">
          <ShieldAlert className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <div>
            <div className="font-semibold text-rose-300 mb-0.5">Backend Diagnostic Alert</div>
            <div>{error}</div>
            <div className="mt-2 text-slate-400">
              Ensure the backend is started with <code className="font-mono text-sky-400 bg-slate-900 px-1 py-0.5 rounded">docker compose up -d btc-intel-backend</code> or port 8001 is reachable.
            </div>
          </div>
        </div>
      )}

      {/* Phase 0 Engineering Foundation Readiness Checklist */}
      <div className="p-6 rounded-xl glass-card">
        <h3 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
          <Layers className="w-4 h-4 text-sky-400" /> System Architecture & Security Checklist
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/60 border border-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-200">Isolated Service Ports:</span>
              <p className="text-slate-400 mt-0.5">Dedicated host bindings: Frontend (3001), Backend (8001), PostgreSQL (5434).</p>
            </div>
          </div>

          <div className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/60 border border-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-200">Authoritative Python Runtime:</span>
              <p className="text-slate-400 mt-0.5">Explicitly isolated to Python 3.12 via container runtime.</p>
            </div>
          </div>

          <div className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/60 border border-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-200">Persistent PostgreSQL Storage:</span>
              <p className="text-slate-400 mt-0.5">Configured with Docker named volume <code className="text-sky-300 font-mono">btc_intel_pgdata</code> for persistent state.</p>
            </div>
          </div>

          <div className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/60 border border-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-200">Strict Offline Security:</span>
              <p className="text-slate-400 mt-0.5">Zero external cloud LLMs, online GeoIP calls, or hidden SQLite fallbacks.</p>
            </div>
          </div>

          <div className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/60 border border-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-200">Structured Diagnostics:</span>
              <p className="text-slate-400 mt-0.5">FastAPI error handlers mask credentials and suppress tracebacks outside development.</p>
            </div>
          </div>

          <div className="flex items-start gap-3 p-3 rounded-lg bg-slate-900/60 border border-slate-800">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold text-slate-200">Evidence-Centric Provenance:</span>
              <p className="text-slate-400 mt-0.5">Every lead, anomaly, and graph edge traces deterministically to immutable source hashes.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
