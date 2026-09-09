import React from 'react';
import { Filter, X, RefreshCw, CheckSquare, Square, Zap } from 'lucide-react';
import { EntityType, InvestigationFilterState, PriorityBand } from '../../types/investigation';

interface GraphFiltersPanelProps {
  isOpen: boolean;
  onClose: () => void;
  filters: InvestigationFilterState;
  onFiltersChange: (newFilters: InvestigationFilterState) => void;
  stats: {
    totalNodes: number;
    totalEdges: number;
    ipCount: number;
    txCount: number;
    addressCount: number;
    criticalCount: number;
    highCount: number;
  };
}

export const GraphFiltersPanel: React.FC<GraphFiltersPanelProps> = ({
  isOpen,
  onClose,
  filters,
  onFiltersChange,
  stats,
}) => {
  if (!isOpen) return null;

  const toggleEntityType = (type: EntityType) => {
    const next = new Set(filters.entityTypes);
    if (next.has(type)) {
      next.delete(type);
    } else {
      next.add(type);
    }
    onFiltersChange({ ...filters, entityTypes: next });
  };

  const toggleEvidenceClass = (evClass: string) => {
    const next = new Set(filters.evidenceClasses);
    if (next.has(evClass)) {
      next.delete(evClass);
    } else {
      next.add(evClass);
    }
    onFiltersChange({ ...filters, evidenceClasses: next });
  };

  const togglePriorityBand = (band: PriorityBand) => {
    const next = new Set(filters.priorityBands);
    if (next.has(band)) {
      next.delete(band);
    } else {
      next.add(band);
    }
    onFiltersChange({ ...filters, priorityBands: next });
  };

  const toggleOnlyAnomaly = () => {
    onFiltersChange({ ...filters, onlyAnomaly: !filters.onlyAnomaly });
  };

  const handleReset = () => {
    onFiltersChange({
      entityTypes: new Set(['IP', 'TRANSACTION', 'ADDRESS']),
      evidenceClasses: new Set(['OBSERVED', 'DERIVED']),
      priorityBands: new Set(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']),
      onlyAnomaly: false,
      relationshipTypes: new Set(),
    });
  };

  return (
    <aside className="w-64 border-r border-slate-800 bg-investigative-900/95 backdrop-blur-md flex flex-col h-full z-30 select-none overflow-y-auto">
      {/* Panel Header */}
      <div className="p-3.5 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-200 font-semibold text-xs">
          <Filter className="w-4 h-4 text-sky-400" />
          <span>INVESTIGATION FILTERS</span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={handleReset}
            title="Reset Filters"
            className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors"
          >
            <RefreshCw className="w-3 h-3" />
          </button>
          <button
            onClick={onClose}
            title="Close Panel"
            className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="p-4 space-y-6 text-xs font-mono">
        {/* Graph Scope Stats */}
        <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 space-y-2">
          <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
            Graph Topology
          </div>
          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div className="flex flex-col">
              <span className="text-slate-500">Nodes</span>
              <span className="font-bold text-slate-100">{stats.totalNodes}</span>
            </div>
            <div className="flex flex-col">
              <span className="text-slate-500">Relationships</span>
              <span className="font-bold text-slate-100">{stats.totalEdges}</span>
            </div>
            <div className="flex flex-col">
              <span className="text-slate-500">IPs</span>
              <span className="font-bold text-sky-400">{stats.ipCount}</span>
            </div>
            <div className="flex flex-col">
              <span className="text-slate-500">Transactions</span>
              <span className="font-bold text-amber-400">{stats.txCount}</span>
            </div>
          </div>
        </div>

        {/* Entity Types */}
        <div className="space-y-2">
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center justify-between">
            <span>Entity Scope</span>
          </label>
          <div className="space-y-1.5">
            {(['IP', 'TRANSACTION', 'ADDRESS'] as EntityType[]).map((type) => {
              const checked = filters.entityTypes.has(type);
              const color =
                type === 'IP'
                  ? 'text-sky-400'
                  : type === 'TRANSACTION'
                  ? 'text-amber-400'
                  : 'text-emerald-400';
              return (
                <button
                  key={type}
                  onClick={() => toggleEntityType(type)}
                  className="w-full flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80 hover:bg-slate-900 transition-colors"
                >
                  <span className={`font-semibold ${color}`}>{type}</span>
                  {checked ? (
                    <CheckSquare className="w-4 h-4 text-sky-400" />
                  ) : (
                    <Square className="w-4 h-4 text-slate-600" />
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Evidence Class */}
        <div className="space-y-2">
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center justify-between">
            <span>Epistemic Class</span>
          </label>
          <div className="space-y-1.5">
            {[
              { id: 'OBSERVED', label: 'OBSERVED (Direct)', desc: 'Authoritative telemetry' },
              { id: 'DERIVED', label: 'DERIVED (Analytical)', desc: 'Multi-hop correlations' },
            ].map(({ id, label, desc }) => {
              const checked = filters.evidenceClasses.has(id);
              return (
                <button
                  key={id}
                  onClick={() => toggleEvidenceClass(id)}
                  className="w-full flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80 hover:bg-slate-900 transition-colors"
                >
                  <div className="text-left">
                    <div className="font-semibold text-slate-200">{label}</div>
                    <div className="text-[10px] text-slate-500">{desc}</div>
                  </div>
                  {checked ? (
                    <CheckSquare className="w-4 h-4 text-sky-400" />
                  ) : (
                    <Square className="w-4 h-4 text-slate-600" />
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* Priority Bands */}
        <div className="space-y-2">
          <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center justify-between">
            <span>Investigative Priority</span>
          </label>
          <div className="space-y-1.5">
            {(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'] as PriorityBand[]).map((band) => {
              const checked = filters.priorityBands.has(band);
              const color =
                band === 'CRITICAL'
                  ? 'text-rose-400'
                  : band === 'HIGH'
                  ? 'text-amber-400'
                  : band === 'MEDIUM'
                  ? 'text-sky-400'
                  : 'text-slate-400';
              return (
                <button
                  key={band}
                  onClick={() => togglePriorityBand(band)}
                  className="w-full flex items-center justify-between p-2 rounded-lg bg-slate-950/60 border border-slate-800/80 hover:bg-slate-900 transition-colors"
                >
                  <span className={`font-semibold ${color}`}>{band}</span>
                  {checked ? (
                    <CheckSquare className="w-4 h-4 text-sky-400" />
                  ) : (
                    <Square className="w-4 h-4 text-slate-600" />
                  )}
                </button>
              );
            })}
          </div>
        </div>

        {/* ML Anomaly Toggle */}
        <div className="space-y-2 pt-2 border-t border-slate-800/80">
          <button
            onClick={toggleOnlyAnomaly}
            className={`w-full flex items-center justify-between p-2.5 rounded-lg border transition-colors ${
              filters.onlyAnomaly
                ? 'bg-purple-950/40 border-purple-800 text-purple-300'
                : 'bg-slate-950/60 border-slate-800/80 text-slate-400 hover:bg-slate-900'
            }`}
          >
            <div className="flex items-center gap-2">
              <Zap className={`w-4 h-4 ${filters.onlyAnomaly ? 'text-purple-400' : 'text-slate-500'}`} />
              <span className="font-semibold text-[11px]">Only ML Anomalies</span>
            </div>
            {filters.onlyAnomaly ? (
              <CheckSquare className="w-4 h-4 text-purple-400" />
            ) : (
              <Square className="w-4 h-4 text-slate-600" />
            )}
          </button>
        </div>
      </div>
    </aside>
  );
};
