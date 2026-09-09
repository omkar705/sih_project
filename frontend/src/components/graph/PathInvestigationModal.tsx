import React, { useState } from 'react';
import {
  Route,
  X,
  ArrowRight,
  AlertTriangle,
  Loader2,
  Sparkles,
} from 'lucide-react';
import { GraphNode, GraphPathResponse } from '../../types/investigation';
import { investigationApi } from '../../services/investigationApi';

interface PathInvestigationModalProps {
  isOpen: boolean;
  onClose: () => void;
  availableNodes: GraphNode[];
  initialSourceNode?: GraphNode | null;
  initialTargetNode?: GraphNode | null;
  onApplyPathHighlight: (pathResponse: GraphPathResponse) => void;
}

export const PathInvestigationModal: React.FC<PathInvestigationModalProps> = ({
  isOpen,
  onClose,
  availableNodes,
  initialSourceNode,
  initialTargetNode,
  onApplyPathHighlight,
}) => {
  const [sourceId, setSourceId] = useState(initialSourceNode?.id || '');
  const [targetId, setTargetId] = useState(initialTargetNode?.id || '');
  const [maxHops, setMaxHops] = useState(4);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pathResult, setPathResult] = useState<GraphPathResponse | null>(null);

  if (!isOpen) return null;

  const handleFindPath = async () => {
    if (!sourceId.trim() || !targetId.trim()) {
      setError('Please select both source and target entities.');
      return;
    }

    const srcNode = availableNodes.find((n) => n.id === sourceId);
    const tgtNode = availableNodes.find((n) => n.id === targetId);

    const srcType = srcNode?.type || (sourceId.includes('.') ? 'IP' : sourceId.length === 64 ? 'TRANSACTION' : 'ADDRESS');
    const tgtType = tgtNode?.type || (targetId.includes('.') ? 'IP' : targetId.length === 64 ? 'TRANSACTION' : 'ADDRESS');

    setLoading(true);
    setError(null);
    try {
      const res = await investigationApi.findGraphPath(srcType, sourceId, tgtType, targetId, maxHops);
      setPathResult(res);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to compute investigation path.');
    } finally {
      setLoading(false);
    }
  };

  const handleHighlight = () => {
    if (pathResult) {
      onApplyPathHighlight(pathResult);
      onClose();
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm select-none font-mono">
      <div className="w-full max-w-xl rounded-2xl bg-investigative-900 border border-slate-700 shadow-2xl flex flex-col overflow-hidden text-xs text-slate-200 max-h-[85vh]">
        {/* Modal Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2 font-bold text-sm text-white">
            <Route className="w-4 h-4 text-sky-400" />
            <span>BOUNDED PATH INVESTIGATION</span>
          </div>
          <button
            onClick={onClose}
            className="p-1 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Modal Content */}
        <div className="p-5 space-y-5 overflow-y-auto">
          {/* Endpoint Selectors */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Source */}
            <div className="space-y-1.5">
              <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                Source Entity
              </label>
              <input
                type="text"
                value={sourceId}
                onChange={(e) => setSourceId(e.target.value)}
                placeholder="Enter Source IP, TXID, or Address"
                className="w-full p-2 rounded-lg bg-slate-950 border border-slate-700 focus:outline-none focus:border-sky-500 font-mono text-xs text-white"
              />
            </div>

            {/* Target */}
            <div className="space-y-1.5">
              <label className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                Target Entity
              </label>
              <input
                type="text"
                value={targetId}
                onChange={(e) => setTargetId(e.target.value)}
                placeholder="Enter Target IP, TXID, or Address"
                className="w-full p-2 rounded-lg bg-slate-950 border border-slate-700 focus:outline-none focus:border-sky-500 font-mono text-xs text-white"
              />
            </div>
          </div>

          {/* Max Depth Slider */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-slate-400">
              <span>Maximum Search Hops:</span>
              <span className="font-bold text-sky-400">{maxHops} Hops</span>
            </div>
            <input
              type="range"
              min="1"
              max="6"
              value={maxHops}
              onChange={(e) => setMaxHops(Number(e.target.value))}
              className="w-full h-1.5 bg-slate-950 rounded-lg appearance-none cursor-pointer accent-sky-500"
            />
          </div>

          {/* Action Trigger */}
          <button
            onClick={handleFindPath}
            disabled={loading || !sourceId || !targetId}
            className="w-full py-2 px-4 rounded-xl bg-sky-600 hover:bg-sky-500 disabled:bg-slate-800 disabled:text-slate-500 text-white font-semibold flex items-center justify-center gap-2 transition-colors shadow-lg shadow-sky-500/20"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Searching Evidence Graph...</span>
              </>
            ) : (
              <>
                <Route className="w-4 h-4" />
                <span>Search Evidence Path</span>
              </>
            )}
          </button>

          {/* Error notice */}
          {error && (
            <div className="p-3 rounded-xl bg-rose-950/40 border border-rose-800/60 text-rose-300 text-xs">
              {error}
            </div>
          )}

          {/* Path Findings Result */}
          {pathResult && (
            <div className="space-y-4 pt-2 border-t border-slate-800">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-200">
                  {pathResult.found ? 'PATH IDENTIFIED' : 'NO PATH FOUND WITHIN DEPTH'}
                </span>
                {pathResult.found && (
                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-950 text-emerald-400 border border-emerald-800">
                    {pathResult.path_length} RELATIONSHIPS
                  </span>
                )}
              </div>

              {pathResult.found && pathResult.steps.length > 0 && (
                <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                  {pathResult.steps.map((step) => (
                    <div
                      key={step.step_number}
                      className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 flex items-center justify-between gap-2"
                    >
                      <div className="flex items-center gap-2 truncate">
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-900 text-slate-400">
                          #{step.step_number}
                        </span>
                        <span className="truncate font-semibold text-slate-300">
                          {step.from_node_id.slice(0, 12)}...
                        </span>
                        <ArrowRight className="w-3.5 h-3.5 text-slate-600 flex-shrink-0" />
                        <span className="truncate font-semibold text-slate-300">
                          {step.to_node_id.slice(0, 12)}...
                        </span>
                      </div>
                      <span className="px-1.5 py-0.5 rounded text-[9px] font-mono bg-sky-950 text-sky-400 border border-sky-800 flex-shrink-0">
                        {step.relationship_type}
                      </span>
                    </div>
                  ))}
                </div>
              )}

              {/* Disclaimer */}
              <div className="p-3 rounded-xl bg-amber-950/30 border border-amber-800/50 space-y-1">
                <div className="flex items-center gap-1.5 text-amber-300 font-semibold text-[11px]">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  <span>Forensic Caveat</span>
                </div>
                <p className="text-[10px] text-amber-400/80 leading-relaxed">
                  {pathResult.disclaimer}
                </p>
              </div>

              {/* Highlight Action */}
              {pathResult.found && (
                <button
                  onClick={handleHighlight}
                  className="w-full py-2 px-4 rounded-xl bg-amber-600 hover:bg-amber-500 text-white font-semibold flex items-center justify-center gap-2 transition-colors shadow-lg shadow-amber-500/20"
                >
                  <Sparkles className="w-4 h-4" />
                  <span>Highlight Path on Graph</span>
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
