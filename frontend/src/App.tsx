import React from 'react';
import { Shield, Terminal, ArrowRight, Activity, GitBranch } from 'lucide-react';
import { HealthStatus } from './components/HealthStatus';

export const App: React.FC = () => {
  return (
    <div className="min-h-screen bg-investigative-950 text-slate-100 flex flex-col">
      {/* Top Navigation Bar */}
      <header className="border-b border-slate-800/80 bg-investigative-900/90 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-sky-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/10 border border-sky-400/20">
              <Shield className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-white tracking-wide text-sm sm:text-base">
                  BITCOIN INVESTIGATIVE INTELLIGENCE
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-sky-950 text-sky-400 border border-sky-800">
                  SIH 26146
                </span>
              </div>
              <p className="text-[11px] text-slate-400">
                National Technical Research Organisation (NTRO) • Offline-First Platform
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs font-mono text-slate-300">
              <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></div>
              <span>AIR-GAPPED READY</span>
            </div>
            <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-950/60 border border-indigo-800/50 text-xs font-medium text-indigo-300">
              <GitBranch className="w-3.5 h-3.5" />
              <span>Phase 0</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Mental Model & Product Philosophy Banner */}
        <section className="p-6 rounded-2xl bg-gradient-to-r from-slate-900/90 via-investigative-900 to-slate-900/90 border border-slate-800/80 shadow-2xl">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
            <div className="space-y-2 max-w-2xl">
              <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-950/80 text-amber-300 border border-amber-800/60">
                <span>Core Principle</span>
                <span>•</span>
                <span className="font-mono">Evidence, Not Verdicts</span>
              </div>
              <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
                Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
              </h1>
              <p className="text-xs sm:text-sm text-slate-400 leading-relaxed">
                The platform helps human investigators search transaction haystacks without replacing investigator judgment.
                Distinctions between observed facts, derived features, and investigative hypotheses are strictly preserved.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800/80 text-xs font-mono text-slate-400 space-y-1.5">
              <div className="text-slate-200 font-semibold mb-1 flex items-center gap-1.5">
                <Terminal className="w-3.5 h-3.5 text-sky-400" /> Pipeline Mental Model
              </div>
              <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-sky-300">
                <span className="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">Raw Data</span>
                <ArrowRight className="w-3 h-3 text-slate-600" />
                <span className="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">Correlation</span>
                <ArrowRight className="w-3 h-3 text-slate-600" />
                <span className="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">Graph Intel</span>
                <ArrowRight className="w-3 h-3 text-slate-600" />
                <span className="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">AI/ML</span>
                <ArrowRight className="w-3 h-3 text-slate-600" />
                <span className="bg-emerald-950/80 text-emerald-300 px-1.5 py-0.5 rounded border border-emerald-800">Investigator Lead</span>
              </div>
            </div>
          </div>
        </section>

        {/* Real-time Health Diagnostics */}
        <section>
          <HealthStatus />
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-investigative-900/60 py-6">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-400">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-sky-400" />
            <span>SIH 26146 Prototype Foundation • Authoritative Runtime: Python 3.12 (Docker)</span>
          </div>
          <div>
            <span>Isolated Environment • DeepPrep Untouched • Ports: 3001, 8001, 5434</span>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default App;
