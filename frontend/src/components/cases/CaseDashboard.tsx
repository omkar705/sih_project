/**
 * Investigation Cases Dashboard.
 * 
 * Central command hub for all active, archived, and closed cases.
 * Features metrics HUD, status/priority filtering, full-text case search,
 * and cross-case recurrence detection.
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  Briefcase,
  Plus,
  Search,
  AlertTriangle,
  Clock,
  Shield,
  Layers,
  CheckCircle2,
  Trash2,
  Loader2,
  Share2,
  AlertCircle,
} from 'lucide-react';
import {
  InvestigationCase,
  CaseStatus,
  CaseWorkflowPriority,
  RecurringEntityItem,
} from '../../types/cases';
import { casesApi } from '../../services/casesApi';
import { NewCaseModal } from './NewCaseModal';
import { CaseDetailWorkspace } from './CaseDetailWorkspace';

interface CaseDashboardProps {
  onInspectInGraph: (entityType: string, entityId: string) => void;
}

export const CaseDashboard: React.FC<CaseDashboardProps> = ({ onInspectInGraph }) => {
  const [cases, setCases] = useState<InvestigationCase[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & Search
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [priorityFilter, setPriorityFilter] = useState<string>('ALL');

  // Selected Case (for Detail Workspace view)
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);

  // New Case Modal
  const [showNewCaseModal, setShowNewCaseModal] = useState(false);

  // Recurring entities
  const [recurringEntities, setRecurringEntities] = useState<RecurringEntityItem[]>([]);
  const [showRecurrenceDrawer, setShowRecurrenceDrawer] = useState(false);

  const fetchDashboardData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [casesRes, recurRes] = await Promise.all([
        casesApi.listCases({
          status: statusFilter === 'ALL' ? undefined : statusFilter,
          workflow_priority: priorityFilter === 'ALL' ? undefined : priorityFilter,
          search: searchQuery.trim() || undefined,
          limit: 100,
        }),
        casesApi.getRecurringEntities(2).catch(() => ({ total_count: 0, min_cases: 2, items: [] })),
      ]);

      setCases(casesRes.items);
      setRecurringEntities(recurRes.items);
    } catch (err: unknown) {
      const e = err as { message?: string };
      setError(e.message || 'Failed to load case dashboard.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, priorityFilter, searchQuery]);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  // Handle case deletion
  const handleDeleteCase = async (e: React.MouseEvent, caseId: string) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to permanently delete this investigation case dossier? Authoritative evidence records in Phase 3 will remain untouched.')) {
      return;
    }

    try {
      await casesApi.deleteCase(caseId);
      if (selectedCaseId === caseId) {
        setSelectedCaseId(null);
      }
      fetchDashboardData();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error deleting case: ${e.message}`);
    }
  };

  // If a case is selected, render the full Detail Workspace
  if (selectedCaseId) {
    return (
      <CaseDetailWorkspace
        caseId={selectedCaseId}
        onBack={() => {
          setSelectedCaseId(null);
          fetchDashboardData();
        }}
        onInspectInGraph={onInspectInGraph}
      />
    );
  }

  // Dashboard Metrics
  const totalCases = cases.length;
  const activeCases = cases.filter((c) => c.status === 'ACTIVE').length;
  const urgentCases = cases.filter((c) => c.workflow_priority === 'URGENT').length;
  const totalRecurringCount = recurringEntities.length;

  const priorityBadgeStyle = (p: CaseWorkflowPriority) => {
    switch (p) {
      case 'URGENT':
        return 'bg-rose-950/80 text-rose-300 border-rose-800';
      case 'HIGH':
        return 'bg-amber-950/80 text-amber-300 border-amber-800';
      case 'MEDIUM':
        return 'bg-sky-950/80 text-sky-300 border-sky-800';
      case 'LOW':
        return 'bg-slate-900 text-slate-400 border-slate-800';
    }
  };

  const statusBadgeStyle = (s: CaseStatus) => {
    switch (s) {
      case 'ACTIVE':
        return 'bg-emerald-950/80 text-emerald-300 border-emerald-800';
      case 'ARCHIVED':
        return 'bg-slate-900 text-slate-400 border-slate-700';
      case 'CLOSED':
        return 'bg-indigo-950/80 text-indigo-300 border-indigo-800';
    }
  };

  return (
    <div className="flex-1 flex flex-col bg-investigative-950 overflow-hidden select-none">
      {/* Scrollable Container */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6 max-w-7xl w-full mx-auto">
        {/* Top Header & New Case CTA */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-sky-950 text-sky-400 border border-sky-800">
                FORENSIC INVESTIGATION WORKSPACE
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight mt-1">
              Active Investigation Cases
            </h1>
            <p className="text-xs text-slate-400">
              Persistent investigator dossiers, frozen analytical snapshots, and workflow action tracking.
            </p>
          </div>

          <button
            onClick={() => setShowNewCaseModal(true)}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold shadow-lg shadow-sky-600/20 transition-all self-start sm:self-center"
          >
            <Plus className="w-4 h-4" />
            <span>Open New Case</span>
          </button>
        </div>

        {/* Metrics HUD */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800/80 flex items-center justify-between">
            <div className="space-y-1">
              <span className="text-[10px] font-mono uppercase text-slate-400">Total Cases</span>
              <div className="text-2xl font-bold font-mono text-white">{totalCases}</div>
            </div>
            <div className="w-10 h-10 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-center text-slate-400">
              <Briefcase className="w-5 h-5" />
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800/80 flex items-center justify-between">
            <div className="space-y-1">
              <span className="text-[10px] font-mono uppercase text-slate-400">Active Inquiries</span>
              <div className="text-2xl font-bold font-mono text-emerald-400">{activeCases}</div>
            </div>
            <div className="w-10 h-10 rounded-xl bg-emerald-950/60 border border-emerald-800/60 flex items-center justify-center text-emerald-400">
              <CheckCircle2 className="w-5 h-5" />
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800/80 flex items-center justify-between">
            <div className="space-y-1">
              <span className="text-[10px] font-mono uppercase text-slate-400">Urgent Triage</span>
              <div className="text-2xl font-bold font-mono text-rose-400">{urgentCases}</div>
            </div>
            <div className="w-10 h-10 rounded-xl bg-rose-950/60 border border-rose-800/60 flex items-center justify-center text-rose-400">
              <Clock className="w-5 h-5" />
            </div>
          </div>

          <div
            onClick={() => setShowRecurrenceDrawer(!showRecurrenceDrawer)}
            className="p-4 rounded-2xl bg-slate-950/80 border border-amber-800/60 hover:border-amber-600 transition-colors cursor-pointer flex items-center justify-between"
          >
            <div className="space-y-1">
              <span className="text-[10px] font-mono uppercase text-amber-300">Recurring Entities</span>
              <div className="text-2xl font-bold font-mono text-amber-400">{totalRecurringCount}</div>
            </div>
            <div className="w-10 h-10 rounded-xl bg-amber-950/60 border border-amber-800/60 flex items-center justify-center text-amber-400">
              <AlertTriangle className="w-5 h-5" />
            </div>
          </div>
        </div>

        {/* Cross-Case Recurrence Drawer if opened or has recurring items */}
        {showRecurrenceDrawer && (
          <div className="p-4 rounded-2xl bg-amber-950/20 border border-amber-800/50 space-y-3 animate-in fade-in duration-150">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                <h3 className="text-xs font-bold text-amber-200">Cross-Case Entity Recurrence Intelligence</h3>
              </div>
              <button
                onClick={() => setShowRecurrenceDrawer(false)}
                className="text-[11px] text-amber-400 hover:text-amber-200 underline"
              >
                Hide
              </button>
            </div>
            <p className="text-[11px] text-amber-300/80 leading-relaxed">
              Cross-case recurrence indicates investigative co-occurrence across separate case files. It does NOT imply criminal association, ownership, identity, or guilt.
            </p>

            {recurringEntities.length === 0 ? (
              <div className="text-xs text-slate-400 italic py-2">No recurring entities detected across cases.</div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5 pt-1">
                {recurringEntities.map((item, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-xl bg-slate-950 border border-amber-800/40 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="px-1.5 py-0.2 rounded text-[9px] font-mono bg-amber-950 text-amber-300 border border-amber-800">
                        {item.entity_type}
                      </span>
                      <span className="font-mono text-[10px] font-bold text-amber-400">
                        Appears in {item.case_count} Cases
                      </span>
                    </div>
                    <div className="font-mono text-slate-200 text-[11px] truncate" title={item.entity_id}>
                      {item.entity_id}
                    </div>
                    <div className="flex items-center justify-between pt-1 text-[10px]">
                      <button
                        onClick={() => onInspectInGraph(item.entity_type, item.entity_id)}
                        className="text-sky-400 hover:text-sky-300 flex items-center gap-1 font-semibold"
                      >
                        <Share2 className="w-3 h-3" /> Graph
                      </button>
                      <span className="text-slate-500">{item.cases.length} files</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Filters & Search Toolbar */}
        <div className="p-3.5 rounded-2xl bg-slate-950/70 border border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs">
          {/* Search Input */}
          <div className="relative flex-1 min-w-[240px]">
            <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by case number, title, or lead investigator..."
              className="w-full pl-9 pr-3 py-1.5 rounded-xl bg-investigative-900 border border-slate-800 text-white placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors"
            />
          </div>

          {/* Filters */}
          <div className="flex items-center gap-2.5">
            <div className="flex items-center gap-1.5">
              <span className="text-slate-400 text-[11px]">Status:</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-2.5 py-1 rounded-lg bg-investigative-900 border border-slate-800 text-slate-200 focus:outline-none focus:border-sky-500 transition-colors cursor-pointer text-xs"
              >
                <option value="ALL">All Statuses</option>
                <option value="ACTIVE">ACTIVE</option>
                <option value="CLOSED">CLOSED</option>
                <option value="ARCHIVED">ARCHIVED</option>
              </select>
            </div>

            <div className="flex items-center gap-1.5">
              <span className="text-slate-400 text-[11px]">Urgency:</span>
              <select
                value={priorityFilter}
                onChange={(e) => setPriorityFilter(e.target.value)}
                className="px-2.5 py-1 rounded-lg bg-investigative-900 border border-slate-800 text-slate-200 focus:outline-none focus:border-sky-500 transition-colors cursor-pointer text-xs"
              >
                <option value="ALL">All Priorities</option>
                <option value="URGENT">URGENT</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
            </div>
          </div>
        </div>

        {/* Error Display */}
        {error && (
          <div className="p-4 rounded-xl bg-rose-950/30 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Cases Grid / List */}
        {loading ? (
          <div className="py-16 text-center text-slate-400 space-y-3">
            <Loader2 className="w-8 h-8 animate-spin text-sky-500 mx-auto" />
            <div className="text-xs font-mono">Loading investigation workspaces...</div>
          </div>
        ) : cases.length === 0 ? (
          <div className="py-16 text-center text-slate-500 border border-slate-800/80 rounded-2xl bg-slate-950/40 space-y-3">
            <Briefcase className="w-10 h-10 mx-auto text-slate-600" />
            <div className="text-sm font-semibold text-slate-400">No investigation cases found</div>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              Create an investigation case above to begin linking blockchain transactions, peer IPs, and analytical findings.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {cases.map((c) => (
              <div
                key={c.id}
                onClick={() => setSelectedCaseId(c.id)}
                className="group p-5 rounded-2xl bg-slate-950/70 border border-slate-800 hover:border-sky-800/80 transition-all cursor-pointer space-y-3.5 shadow-lg shadow-black/20 relative"
              >
                {/* Card Header: Case Number & Badges */}
                <div className="flex items-center justify-between">
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-sky-950 text-sky-400 border border-sky-800">
                    {c.case_number}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <span
                      className={`px-2 py-0.5 rounded text-[9px] font-mono font-semibold border ${statusBadgeStyle(
                        c.status
                      )}`}
                    >
                      {c.status}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded text-[9px] font-mono font-semibold border ${priorityBadgeStyle(
                        c.workflow_priority
                      )}`}
                    >
                      {c.workflow_priority}
                    </span>
                  </div>
                </div>

                {/* Title & Summary */}
                <div className="space-y-1">
                  <h3 className="text-sm font-bold text-white group-hover:text-sky-300 transition-colors line-clamp-1">
                    {c.title}
                  </h3>
                  <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                    {c.summary || 'No summary objective recorded for this case.'}
                  </p>
                </div>

                {/* Meta details */}
                <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-400">
                  <div className="flex items-center gap-3">
                    <span className="flex items-center gap-1 font-mono">
                      <Layers className="w-3 h-3 text-sky-400" /> {c.entity_count || 0}
                    </span>
                    <span className="flex items-center gap-1 font-mono">
                      <Shield className="w-3 h-3 text-indigo-400" /> {c.finding_count || 0}
                    </span>
                    <span className="flex items-center gap-1 font-mono">
                      <CheckCircle2 className="w-3 h-3 text-emerald-400" /> {c.open_action_count || 0}
                    </span>
                  </div>
                  <button
                    onClick={(e) => handleDeleteCase(e, c.id)}
                    className="p-1 rounded text-slate-600 hover:text-rose-400 hover:bg-rose-950/40 transition-colors"
                    title="Delete case dossier"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>

                {/* Footer: Investigator & Last Updated */}
                <div className="flex items-center justify-between text-[10px] text-slate-500 font-mono pt-1">
                  <span>{c.lead_investigator || 'Unassigned'}</span>
                  <span>{new Date(c.updated_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* New Case Modal */}
      <NewCaseModal
        isOpen={showNewCaseModal}
        onClose={() => setShowNewCaseModal(false)}
        onCaseCreated={(newCase) => {
          setSelectedCaseId(newCase.id);
          fetchDashboardData();
        }}
      />
    </div>
  );
};
