import React, { useEffect, useState } from 'react';
import {
  X,
  Shield,
  GitBranch,
  Check,
  Copy,
  ChevronRight,
  AlertTriangle,
  Pin,
  Target,
  HelpCircle,
  TrendingUp,
  Activity,
  Loader2,
  Database,
  FolderPlus,
} from 'lucide-react';
import {
  GraphNode,
  GraphEdge,
  EntityPriority,
  InvestigativeExplanation,
  EntityIntelligence,
  PriorityBand,
} from '../../types/investigation';
import { investigationApi } from '../../services/investigationApi';
import { EdgeEvidencePanel } from './EdgeEvidencePanel';
import { AttachToCaseModal } from '../cases/AttachToCaseModal';
import { CaseEntityType } from '../../types/cases';

interface ContextIntelligencePanelProps {
  isOpen: boolean;
  onClose: () => void;
  selectedNode: GraphNode | null;
  selectedEdge: GraphEdge | null;
  pinnedNodeIds: Set<string>;
  onTogglePinNode: (nodeId: string) => void;
  onExpandNode: (node: GraphNode, hops: number) => void;
  onFocusNode: (nodeId: string) => void;
  onSelectNode: (type: string, id: string) => void;
  onSetPathEndpoint: (node: GraphNode, role: 'source' | 'target') => void;
}

export const ContextIntelligencePanel: React.FC<ContextIntelligencePanelProps> = ({
  isOpen,
  onClose,
  selectedNode,
  selectedEdge,
  pinnedNodeIds,
  onTogglePinNode,
  onExpandNode,
  onFocusNode,
  onSelectNode,
  onSetPathEndpoint,
}) => {
  const [priority, setPriority] = useState<EntityPriority | null>(null);
  const [explanation, setExplanation] = useState<InvestigativeExplanation | null>(null);
  const [intel, setIntel] = useState<EntityIntelligence | null>(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [showAttachModal, setShowAttachModal] = useState(false);

  // Fetch contextual intelligence when selectedNode changes
  useEffect(() => {
    if (!selectedNode) {
      setPriority(null);
      setExplanation(null);
      setIntel(null);
      return;
    }

    let isMounted = true;
    const fetchContext = async () => {
      setLoading(true);
      try {
        const [priorityData, explData, intelData] = await Promise.allSettled([
          investigationApi.getEntityPriority(selectedNode.type, selectedNode.id),
          investigationApi.getEntityExplanation(selectedNode.type, selectedNode.id),
          investigationApi.getEntityIntelligence(selectedNode.type, selectedNode.id),
        ]);

        if (isMounted) {
          if (priorityData.status === 'fulfilled') setPriority(priorityData.value);
          else setPriority(null);

          if (explData.status === 'fulfilled') setExplanation(explData.value);
          else setExplanation(null);

          if (intelData.status === 'fulfilled') setIntel(intelData.value);
          else setIntel(null);
        }
      } catch (err) {
        console.error('Error fetching entity context:', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchContext();
    return () => {
      isMounted = false;
    };
  }, [selectedNode]);

  if (!isOpen) return null;

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getPriorityColor = (band?: PriorityBand) => {
    switch (band) {
      case 'CRITICAL':
        return '#f43f5e';
      case 'HIGH':
        return '#f59e0b';
      case 'MEDIUM':
        return '#0284c7';
      default:
        return '#64748b';
    }
  };

  const isPinned = selectedNode ? pinnedNodeIds.has(selectedNode.id) : false;

  return (
    <aside className="w-80 sm:w-96 border-l border-slate-800 bg-investigative-900/95 backdrop-blur-md flex flex-col h-full z-30 select-none overflow-y-auto">
      {/* Panel Header */}
      <div className="p-3.5 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2 text-slate-200 font-semibold text-xs">
          <Shield className="w-4 h-4 text-sky-400" />
          <span>INVESTIGATIVE CONTEXT</span>
        </div>
        <button
          onClick={onClose}
          title="Close Context Panel"
          className="p-1 text-slate-400 hover:text-slate-200 hover:bg-slate-800 rounded transition-colors"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="p-4 space-y-6">
        {/* If Edge Selected */}
        {selectedEdge && !selectedNode && (
          <EdgeEvidencePanel
            edge={selectedEdge}
            onSelectNode={onSelectNode}
          />
        )}

        {/* If Node Selected */}
        {selectedNode && (
          <div className="space-y-6 font-mono text-xs text-slate-300">
            {loading && (
              <div className="flex items-center gap-2 p-2 rounded-lg bg-sky-950/40 border border-sky-800/50 text-sky-400 text-[11px]">
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Syncing multi-phase intelligence...</span>
              </div>
            )}

            {/* Entity Header & Identifier */}
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-sky-950 text-sky-400 border border-sky-800">
                  {selectedNode.type}
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-950 text-slate-400 border border-slate-800">
                  {selectedNode.epistemic_status || 'OBSERVED'}
                </span>
              </div>

              <div className="flex items-center justify-between gap-2 p-2 rounded-lg bg-slate-950/80 border border-slate-800">
                <div className="truncate font-semibold text-white">
                  {selectedNode.id}
                </div>
                <button
                  onClick={() => handleCopy(selectedNode.id)}
                  title="Copy Identifier"
                  className="p-1 text-slate-400 hover:text-slate-200"
                >
                  {copied ? (
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                  ) : (
                    <Copy className="w-3.5 h-3.5" />
                  )}
                </button>
              </div>
            </div>

            {/* Investigative Actions Toolbar */}
            <div className="grid grid-cols-2 gap-2">
              <button
                onClick={() => onExpandNode(selectedNode, 1)}
                className="py-1.5 px-2.5 rounded-lg bg-sky-950/50 border border-sky-800/80 hover:bg-sky-900/50 text-sky-300 flex items-center justify-center gap-1.5 text-xs font-semibold transition-colors"
              >
                <GitBranch className="w-3.5 h-3.5" />
                <span>Expand 1-Hop</span>
              </button>

              <button
                onClick={() => onFocusNode(selectedNode.id)}
                className="py-1.5 px-2.5 rounded-lg bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-300 flex items-center justify-center gap-1.5 text-xs font-semibold transition-colors"
              >
                <Target className="w-3.5 h-3.5 text-amber-400" />
                <span>Focus Node</span>
              </button>

              <button
                onClick={() => onTogglePinNode(selectedNode.id)}
                className={`py-1.5 px-2.5 rounded-lg border flex items-center justify-center gap-1.5 text-xs font-semibold transition-colors ${
                  isPinned
                    ? 'bg-pink-950/50 border-pink-800 text-pink-300'
                    : 'bg-slate-900 border-slate-800 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
                }`}
              >
                <Pin className="w-3.5 h-3.5" />
                <span>{isPinned ? 'Pinned' : 'Pin Entity'}</span>
              </button>

              <button
                onClick={() => onSetPathEndpoint(selectedNode, 'source')}
                className="py-1.5 px-2.5 rounded-lg bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-300 flex items-center justify-center gap-1.5 text-xs font-semibold transition-colors"
              >
                <Activity className="w-3.5 h-3.5 text-emerald-400" />
                <span>Path Origin</span>
              </button>
            </div>

            {/* Attach to Case CTA */}
            <button
              onClick={() => setShowAttachModal(true)}
              className="w-full py-2 px-3 rounded-xl bg-indigo-950/70 hover:bg-indigo-900/70 border border-indigo-800/80 text-indigo-200 flex items-center justify-center gap-2 text-xs font-semibold shadow-md shadow-indigo-950/40 transition-colors"
            >
              <FolderPlus className="w-3.5 h-3.5 text-indigo-400" />
              <span>Attach to Investigation Case</span>
            </button>

            {/* Priority Score Card */}
            {(priority || selectedNode.priority_score !== undefined) && (
              <div className="p-3.5 rounded-xl bg-slate-950/90 border border-slate-800 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                    Investigative Priority
                  </span>
                  <span
                    className="px-2 py-0.5 rounded text-[10px] font-bold"
                    style={{
                      backgroundColor: `${getPriorityColor(priority?.priority_band || selectedNode.priority_band || 'LOW')}20`,
                      color: getPriorityColor(priority?.priority_band || selectedNode.priority_band || 'LOW'),
                      border: `1px solid ${getPriorityColor(priority?.priority_band || selectedNode.priority_band || 'LOW')}60`,
                    }}
                  >
                    {priority?.priority_band || selectedNode.priority_band || 'LOW'}
                  </span>
                </div>

                <div className="flex items-baseline justify-between">
                  <div className="text-2xl font-bold text-white tracking-tight">
                    {(priority?.priority_score ?? selectedNode.priority_score ?? 0).toFixed(1)}
                    <span className="text-xs text-slate-500 ml-1">/ 100</span>
                  </div>
                  <div className="text-right text-[11px] text-slate-400">
                    {(priority?.priority_rank ?? priority?.rank) !== undefined && (
                      <div>Rank #{priority?.priority_rank ?? priority?.rank}</div>
                    )}
                    <div className="text-[10px] text-slate-500">
                      {priority?.methodology_version || 'v1.0.0'}
                    </div>
                  </div>
                </div>

                {/* Progress bar */}
                <div className="w-full bg-slate-900 h-2 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${Math.min(100, Math.max(0, priority?.priority_score ?? selectedNode.priority_score ?? 0))}%`,
                      backgroundColor: getPriorityColor(priority?.priority_band || selectedNode.priority_band || 'LOW'),
                    }}
                  />
                </div>
              </div>
            )}

            {/* Why Flagged Explanation */}
            {explanation && (
              <div className="space-y-2">
                <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <HelpCircle className="w-3.5 h-3.5 text-sky-400" />
                  <span>Why Flagged</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs text-slate-300 leading-relaxed">
                  {explanation.narrative_summary}
                </div>
              </div>
            )}

            {/* Contributing Analytical Signals */}
            {((priority && (priority.subsystem_scores || priority.contributing_signals)) || (explanation && explanation.contributing_subsystems)) && (
              <div className="space-y-3">
                <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <TrendingUp className="w-3.5 h-3.5 text-sky-400" />
                  <span>Contributing Signals</span>
                </div>

                <div className="space-y-2">
                  {Object.entries(priority?.subsystem_scores || priority?.contributing_signals || explanation?.contributing_subsystems || {}).map(([sigName, score]) => {
                    const numScore = typeof score === 'number' ? score : (Number((score as any)?.intensity ?? 0));
                    const normScore = numScore <= 1.0 ? numScore * 100 : numScore;
                    return (
                      <div
                        key={sigName}
                        className="p-2 rounded-lg bg-slate-950/60 border border-slate-800/80 space-y-1"
                      >
                        <div className="flex items-center justify-between text-[11px]">
                          <span className="text-slate-300 uppercase font-semibold">
                            {sigName.replace('_', ' ')}
                          </span>
                          <span className="font-bold text-sky-400">
                            {normScore.toFixed(1)}%
                          </span>
                        </div>
                        <div className="w-full bg-slate-900 h-1.5 rounded-full overflow-hidden">
                          <div
                            className="bg-sky-500 h-full rounded-full"
                            style={{ width: `${Math.min(100, normScore)}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Core Metrics */}
            {intel && intel.core_metrics && Object.keys(intel.core_metrics).length > 0 && (
              <div className="space-y-2">
                <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <Database className="w-3.5 h-3.5 text-sky-400" />
                  <span>Entity Telemetry</span>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-950/60 border border-slate-800/80 space-y-1.5">
                  {Object.entries(intel.core_metrics).map(([k, v]) => (
                    <div key={k} className="flex items-center justify-between text-[11px]">
                      <span className="text-slate-400 capitalize">{k.replace('_', ' ')}:</span>
                      <span className="text-slate-200 font-semibold">{String(v)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Next Investigative Actions */}
            {((priority?.suggested_actions && priority.suggested_actions.length > 0) || (explanation?.recommended_actions && explanation.recommended_actions.length > 0)) && (
              <div className="space-y-2">
                <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                  <ChevronRight className="w-3.5 h-3.5 text-emerald-400" />
                  <span>Deterministic Next Actions</span>
                </div>
                <div className="p-3 rounded-xl bg-emerald-950/20 border border-emerald-800/40 space-y-1.5">
                  {(priority?.suggested_actions || explanation?.recommended_actions || []).map((act, idx) => (
                    <div key={idx} className="flex items-start gap-2 text-[11px] text-emerald-300">
                      <span className="text-emerald-500 font-bold">•</span>
                      <span>{act}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Forensic Uncertainty Statement */}
            <div className="p-3 rounded-xl bg-amber-950/30 border border-amber-800/50 space-y-2">
              <div className="flex items-center gap-1.5 text-amber-300 font-semibold text-[11px]">
                <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
                <span>Forensic Philosophy & Limitations</span>
              </div>
              <p className="text-[11px] text-amber-400/80 leading-relaxed">
                {explanation?.uncertainty_statement ||
                  'Investigative priority indicates analytical rank, NOT legal culpability or criminal guilt. Network telemetry indicates observation, not transaction origin or wallet control.'}
              </p>
            </div>
          </div>
        )}

        {/* Empty State when nothing selected */}
        {!selectedNode && !selectedEdge && (
          <div className="py-12 text-center text-slate-500 space-y-3 font-mono">
            <Shield className="w-8 h-8 text-slate-700 mx-auto" />
            <div className="text-xs">No graph element selected</div>
            <p className="text-[11px] text-slate-600 max-w-xs mx-auto">
              Click any IP, transaction, or address node to inspect multi-signal intelligence, or click an edge to inspect evidence provenance.
            </p>
          </div>
        )}
      </div>

      {/* Attach to Case Modal */}
      {selectedNode && (
        <AttachToCaseModal
          isOpen={showAttachModal}
          onClose={() => setShowAttachModal(false)}
          entityType={selectedNode.type as CaseEntityType}
          entityId={selectedNode.id}
          findingSnapshot={priority ? {
            findingType: 'PRIORITY_EVALUATION',
            sourceId: `eval_priority_${selectedNode.id}`,
            investigativePriority: priority.priority_score,
            confidenceBand: priority.confidence_band,
            methodologyVersion: priority.methodology_version || '1.0.0',
            summary: explanation?.narrative_summary || priority.explanation_narrative || 'Investigative priority evaluation.',
            evidenceReferences: priority.contributing_signals ? { signals: priority.contributing_signals } : undefined,
          } : undefined}
        />
      )}
    </aside>
  );
};
