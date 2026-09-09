import React, { useState } from 'react';
import { Shield, GitBranch, Share2, Server, Briefcase } from 'lucide-react';
import { HealthStatus } from './components/HealthStatus';
import { InvestigationGraphWorkspace } from './components/graph/InvestigationGraphWorkspace';
import { CaseDashboard } from './components/cases/CaseDashboard';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'cases' | 'graph' | 'health'>('cases');
  const [graphFocusEntity, setGraphFocusEntity] = useState<{ type: string; id: string } | null>(null);

  const handleInspectInGraph = (entityType: string, entityId: string) => {
    setGraphFocusEntity({ type: entityType, id: entityId });
    setActiveTab('graph');
  };

  return (
    <div className="min-h-screen bg-investigative-950 text-slate-100 flex flex-col font-sans select-none">
      {/* Top Main Navigation Header */}
      <header className="border-b border-slate-800/80 bg-investigative-900/90 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-[1920px] mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
          {/* Logo & Platform Info */}
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-sky-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/10 border border-sky-400/20">
              <Shield className="w-4 h-4 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-white tracking-wide text-xs sm:text-sm">
                  BITCOIN INVESTIGATIVE INTELLIGENCE
                </span>
                <span className="px-1.5 py-0.5 rounded text-[9px] font-mono font-semibold bg-sky-950 text-sky-400 border border-sky-800">
                  SIH 26146
                </span>
              </div>
              <p className="text-[10px] text-slate-400 hidden sm:block">
                National Technical Research Organisation (NTRO) • Offline-First Forensic Platform
              </p>
            </div>
          </div>

          {/* Navigation View Switcher */}
          <div className="flex items-center bg-slate-950/90 p-1 rounded-xl border border-slate-800">
            <button
              onClick={() => setActiveTab('cases')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                activeTab === 'cases'
                  ? 'bg-sky-600 text-white shadow-md shadow-sky-500/20'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <Briefcase className="w-3.5 h-3.5 text-sky-300" />
              <span>Cases Workspace</span>
            </button>

            <button
              onClick={() => setActiveTab('graph')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                activeTab === 'graph'
                  ? 'bg-sky-600 text-white shadow-md shadow-sky-500/20'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <Share2 className="w-3.5 h-3.5 text-indigo-300" />
              <span>Investigation Graph</span>
            </button>

            <button
              onClick={() => setActiveTab('health')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                activeTab === 'health'
                  ? 'bg-sky-600 text-white shadow-md shadow-sky-500/20'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
              }`}
            >
              <Server className="w-3.5 h-3.5 text-emerald-400" />
              <span>Diagnostics</span>
            </button>
          </div>

          {/* Environment Status Badges */}
          <div className="flex items-center gap-2.5">
            <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-800 text-[11px] font-mono text-slate-300">
              <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></div>
              <span>AIR-GAPPED STRICT</span>
            </div>
            <div className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-indigo-950/60 border border-indigo-800/50 text-[11px] font-medium text-indigo-300 font-mono">
              <GitBranch className="w-3 h-3" />
              <span>Phase 11 Workspace</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Hero Container */}
      <main className="flex-1 w-full flex flex-col overflow-hidden">
        {activeTab === 'cases' ? (
          <CaseDashboard onInspectInGraph={handleInspectInGraph} />
        ) : activeTab === 'graph' ? (
          <InvestigationGraphWorkspace focusEntity={graphFocusEntity} />
        ) : (
          <div className="max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 overflow-y-auto">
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
              </div>
            </section>

            {/* Real-time Health Diagnostics */}
            <section>
              <HealthStatus />
            </section>
          </div>
        )}
      </main>
    </div>
  );
};

export default App;
