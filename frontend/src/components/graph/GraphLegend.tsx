import React, { useState } from 'react';
import { ChevronUp, ChevronDown, Layers } from 'lucide-react';

export const GraphLegend: React.FC = () => {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="absolute bottom-4 left-4 z-20 font-mono select-none">
      <div className="rounded-xl bg-slate-950/90 border border-slate-800 backdrop-blur-md shadow-2xl overflow-hidden text-xs">
        {/* Toggle Bar */}
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className="w-full px-3 py-1.5 flex items-center justify-between gap-3 text-slate-300 hover:text-white transition-colors"
        >
          <div className="flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-sky-400" />
            <span className="font-semibold text-[11px]">GRAPH LEGEND</span>
          </div>
          {isExpanded ? (
            <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
          ) : (
            <ChevronUp className="w-3.5 h-3.5 text-slate-500" />
          )}
        </button>

        {/* Collapsible Content */}
        {isExpanded && (
          <div className="p-3.5 pt-1 space-y-3.5 border-t border-slate-800/80 text-[11px] text-slate-400">
            {/* Node Types */}
            <div className="space-y-1.5">
              <div className="font-bold text-slate-300 uppercase tracking-wider text-[10px]">
                Node Entity Types
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded bg-slate-900 border border-sky-400" />
                  <span className="text-slate-300">IP Address (Network Telemetry)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rotate-45 bg-slate-900 border border-amber-400" />
                  <span className="text-slate-300">Transaction (Bitcoin On-Chain)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full bg-slate-900 border border-emerald-400" />
                  <span className="text-slate-300">Bitcoin Address (Script PK)</span>
                </div>
              </div>
            </div>

            {/* Evidence Class */}
            <div className="space-y-1.5">
              <div className="font-bold text-slate-300 uppercase tracking-wider text-[10px]">
                Evidence Classes
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <div className="w-4 h-0.5 bg-slate-200" />
                  <span className="text-slate-300">OBSERVED (Direct Telemetry)</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-4 h-0.5 border-t border-dashed border-amber-400" />
                  <span className="text-slate-300">DERIVED (Multi-Hop Correlation)</span>
                </div>
              </div>
            </div>

            {/* Priority Bands */}
            <div className="space-y-1.5">
              <div className="font-bold text-slate-300 uppercase tracking-wider text-[10px]">
                Priority Bands
              </div>
              <div className="grid grid-cols-2 gap-1.5">
                <div className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-rose-500" />
                  <span className="text-rose-400">CRITICAL</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-amber-500" />
                  <span className="text-amber-400">HIGH</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-sky-500" />
                  <span className="text-sky-400">MEDIUM</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full bg-slate-500" />
                  <span className="text-slate-400">LOW</span>
                </div>
              </div>
            </div>

            {/* Disclaimer */}
            <div className="text-[9px] text-slate-500 border-t border-slate-900 pt-2 leading-relaxed">
              * The graph represents forensic evidence relationships, NOT criminal identity or guilt.
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
