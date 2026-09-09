/**
 * Case Detail Workspace Component.
 * 
 * Comprehensive forensic case console:
 * - Overview
 * - Linked Entities (with "Inspect in Graph")
 * - Analytical Findings (Phase 9 frozen snapshots)
 * - Referenced Evidence (Phase 3 provenance preservation)
 * - Notes & Hypotheses (strictly separated from evidence)
 * - Action Tracker
 * - Activity Timeline (audit trail)
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  ArrowLeft,
  Briefcase,
  FileText,
  ShieldAlert,
  Calendar,
  User,
  Tag,
  Share2,
  Trash2,
  Plus,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Copy,
  Check,
  History,
  Loader2,
  Database,
  Link as LinkIcon,
} from 'lucide-react';
import {
  CaseDetail,
  CaseEntityType,
  CaseStatus,
  CaseWorkflowPriority,
  NoteType,
  ActionPriority,
  ActionStatus,
  ReferenceRole,
} from '../../types/cases';
import { casesApi } from '../../services/casesApi';

interface CaseDetailWorkspaceProps {
  caseId: string;
  onBack: () => void;
  onInspectInGraph: (entityType: string, entityId: string) => void;
}

type TabType = 'overview' | 'entities' | 'findings' | 'evidence' | 'notes' | 'actions' | 'timeline';

export const CaseDetailWorkspace: React.FC<CaseDetailWorkspaceProps> = ({
  caseId,
  onBack,
  onInspectInGraph,
}) => {
  const [caseData, setCaseData] = useState<CaseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabType>('overview');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // New Entity Form State
  const [showAddEntity, setShowAddEntity] = useState(false);
  const [newEntityType, setNewEntityType] = useState<CaseEntityType>('IP');
  const [newEntityId, setNewEntityId] = useState('');
  const [newEntityRole, setNewEntityRole] = useState<ReferenceRole>('PRIMARY');
  const [newEntityNotes, setNewEntityNotes] = useState('');

  // New Note Form State
  const [showAddNote, setShowAddNote] = useState(false);
  const [newNoteType, setNewNoteType] = useState<NoteType>('OBSERVATION');
  const [newNoteText, setNewNoteText] = useState('');
  const [newNoteAuthor, setNewNoteAuthor] = useState('');

  // New Action Form State
  const [showAddAction, setShowAddAction] = useState(false);
  const [newActionTitle, setNewActionTitle] = useState('');
  const [newActionDesc, setNewActionDesc] = useState('');
  const [newActionPriority, setNewActionPriority] = useState<ActionPriority>('MEDIUM');
  const [newActionAssignee, setNewActionAssignee] = useState('');

  const loadCase = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await casesApi.getCase(caseId);
      setCaseData(data);
    } catch (err: unknown) {
      const e = err as { message?: string };
      setError(e.message || 'Failed to load case dossier.');
    } finally {
      setLoading(false);
    }
  }, [caseId]);

  useEffect(() => {
    loadCase();
  }, [loadCase]);

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  // Status and Priority updates
  const handleUpdateStatus = async (newStatus: CaseStatus) => {
    if (!caseData) return;
    try {
      await casesApi.updateCase(caseData.id, { status: newStatus });
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  const handleUpdateWorkflowPriority = async (newPriority: CaseWorkflowPriority) => {
    if (!caseData) return;
    try {
      await casesApi.updateCase(caseData.id, { workflow_priority: newPriority });
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  // Add Entity
  const handleAddEntity = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newEntityId.trim() || !caseData) return;
    try {
      await casesApi.addEntity(caseData.id, {
        entity_type: newEntityType,
        entity_id: newEntityId.trim(),
        reference_role: newEntityRole,
        notes: newEntityNotes.trim() || undefined,
      });
      setNewEntityId('');
      setNewEntityNotes('');
      setShowAddEntity(false);
      loadCase();
    } catch (err: unknown) {
      const e = err as { response?: { data?: { error?: { message?: string } } }; message?: string };
      alert(e.response?.data?.error?.message || e.message || 'Failed to add entity.');
    }
  };

  const handleRemoveEntity = async (refId: string) => {
    if (!confirm('Remove this entity reference from the case dossier?')) return;
    try {
      await casesApi.removeEntity(caseId, refId);
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  // Add Note
  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newNoteText.trim() || !caseData) return;
    try {
      await casesApi.addNote(caseData.id, {
        note_type: newNoteType,
        text: newNoteText.trim(),
        author: newNoteAuthor.trim() || undefined,
      });
      setNewNoteText('');
      setShowAddNote(false);
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  const handleDeleteNote = async (noteId: string) => {
    if (!confirm('Delete this investigator note?')) return;
    try {
      await casesApi.deleteNote(caseId, noteId);
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  // Add Action
  const handleAddAction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newActionTitle.trim() || !caseData) return;
    try {
      await casesApi.createAction(caseData.id, {
        title: newActionTitle.trim(),
        description: newActionDesc.trim() || undefined,
        priority: newActionPriority,
        assigned_to: newActionAssignee.trim() || undefined,
      });
      setNewActionTitle('');
      setNewActionDesc('');
      setShowAddAction(false);
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  const handleToggleActionStatus = async (actionId: string, currentStatus: ActionStatus) => {
    const nextStatus: ActionStatus = currentStatus === 'DONE' ? 'TODO' : 'DONE';
    try {
      await casesApi.updateAction(caseId, actionId, { status: nextStatus });
      loadCase();
    } catch (err: unknown) {
      const e = err as { message?: string };
      alert(`Error: ${e.message}`);
    }
  };

  if (loading) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-slate-400 space-y-3">
        <Loader2 className="w-8 h-8 animate-spin text-sky-500" />
        <span className="text-xs font-mono">Loading investigation dossier...</span>
      </div>
    );
  }

  if (error || !caseData) {
    return (
      <div className="flex-1 p-8 max-w-2xl mx-auto space-y-4">
        <button
          onClick={onBack}
          className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-white"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Cases
        </button>
        <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-800 text-rose-300 text-xs">
          {error || 'Case not found.'}
        </div>
      </div>
    );
  }

  const priorityStyles: Record<CaseWorkflowPriority, string> = {
    URGENT: 'bg-rose-950 text-rose-300 border-rose-800',
    HIGH: 'bg-amber-950 text-amber-300 border-amber-800',
    MEDIUM: 'bg-sky-950 text-sky-300 border-sky-800',
    LOW: 'bg-slate-900 text-slate-300 border-slate-800',
  };

  const statusStyles: Record<CaseStatus, string> = {
    ACTIVE: 'bg-emerald-950 text-emerald-300 border-emerald-800',
    ARCHIVED: 'bg-slate-900 text-slate-400 border-slate-700',
    CLOSED: 'bg-indigo-950 text-indigo-300 border-indigo-800',
  };

  return (
    <div className="flex-1 flex flex-col bg-investigative-950 overflow-hidden">
      {/* Top Breadcrumb & Actions Bar */}
      <div className="border-b border-slate-800/80 bg-investigative-900/70 px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="p-1.5 rounded-lg border border-slate-800 bg-slate-950 text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            title="Back to Case Dashboard"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div className="flex items-center gap-2.5">
            <span className="px-2.5 py-0.5 rounded text-xs font-mono font-bold bg-sky-950 text-sky-400 border border-sky-800">
              {caseData.case_number}
            </span>
            <h1 className="text-base font-bold text-white tracking-wide">{caseData.title}</h1>
          </div>
        </div>

        {/* Status & Priority Selectors */}
        <div className="flex items-center gap-3">
          {/* Status Badge Dropdown */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-slate-400 text-[11px]">Status:</span>
            <select
              value={caseData.status}
              onChange={(e) => handleUpdateStatus(e.target.value as CaseStatus)}
              className={`px-2.5 py-1 rounded-lg border text-xs font-semibold focus:outline-none cursor-pointer ${
                statusStyles[caseData.status]
              }`}
            >
              <option value="ACTIVE">ACTIVE</option>
              <option value="CLOSED">CLOSED</option>
              <option value="ARCHIVED">ARCHIVED</option>
            </select>
          </div>

          {/* Workflow Urgency Dropdown */}
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-slate-400 text-[11px]">Workflow Urgency:</span>
            <select
              value={caseData.workflow_priority}
              onChange={(e) => handleUpdateWorkflowPriority(e.target.value as CaseWorkflowPriority)}
              className={`px-2.5 py-1 rounded-lg border text-xs font-semibold focus:outline-none cursor-pointer ${
                priorityStyles[caseData.workflow_priority]
              }`}
            >
              <option value="URGENT">URGENT</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="border-b border-slate-800 bg-investigative-900/40 px-6 flex items-center gap-2 overflow-x-auto">
        {[
          { id: 'overview', label: 'Overview', icon: Briefcase, count: null },
          { id: 'entities', label: 'Linked Entities', icon: LinkIcon, count: caseData.entities.length },
          { id: 'findings', label: 'Findings Snapshots', icon: ShieldAlert, count: caseData.findings.length },
          { id: 'evidence', label: 'Referenced Evidence', icon: Database, count: caseData.evidence_references.length },
          { id: 'notes', label: 'Notes & Hypotheses', icon: FileText, count: caseData.notes.length },
          { id: 'actions', label: 'Actions / Tasks', icon: CheckCircle2, count: caseData.actions.length },
          { id: 'timeline', label: 'Audit Timeline', icon: History, count: caseData.activity_events.length },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as TabType)}
              className={`flex items-center gap-2 px-3.5 py-3 border-b-2 text-xs font-semibold transition-all whitespace-nowrap ${
                isActive
                  ? 'border-sky-500 text-sky-400 bg-sky-950/20'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:border-slate-700'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-sky-400' : 'text-slate-500'}`} />
              <span>{tab.label}</span>
              {tab.count !== null && (
                <span
                  className={`px-1.5 py-0.2 rounded-full text-[10px] font-mono ${
                    isActive ? 'bg-sky-900/80 text-sky-200' : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Tab Contents Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6 max-w-7xl w-full mx-auto">
        {/* TAB 1: OVERVIEW */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Forensic Rule Notice */}
            <div className="p-3.5 rounded-2xl bg-amber-950/20 border border-amber-800/40 flex items-start gap-3">
              <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <span className="font-semibold text-amber-200">Investigative Operational Boundary:</span>
                <p className="text-amber-400/80 leading-relaxed text-[11px]">
                  Case priority indicates investigator workflow triage speed, NOT legal probability of guilt.
                  Investigator notes and working hypotheses represent preliminary human interpretation and are strictly isolated from verified empirical evidence.
                </p>
              </div>
            </div>

            {/* Top Grid: Case Meta & Objective */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Summary & Objective */}
              <div className="lg:col-span-2 p-5 rounded-2xl bg-slate-950/60 border border-slate-800 space-y-3">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                  <FileText className="w-3.5 h-3.5 text-sky-400" />
                  <span>Case Objective & Scope</span>
                </h3>
                <p className="text-xs text-slate-300 leading-relaxed whitespace-pre-wrap">
                  {caseData.summary || 'No formal case objective provided. Use case actions and notes to document the direction of inquiry.'}
                </p>

                {caseData.tags && caseData.tags.length > 0 && (
                  <div className="pt-3 border-t border-slate-800/80 flex items-center gap-2 flex-wrap">
                    <Tag className="w-3.5 h-3.5 text-slate-500" />
                    {caseData.tags.map((tag) => (
                      <span
                        key={tag}
                        className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-900 border border-slate-800 text-slate-300"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Dossier Telemetry */}
              <div className="p-5 rounded-2xl bg-slate-950/60 border border-slate-800 space-y-4">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                  <Briefcase className="w-3.5 h-3.5 text-indigo-400" />
                  <span>Dossier Overview</span>
                </h3>
                <div className="space-y-2.5 text-xs">
                  <div className="flex items-center justify-between pb-2 border-b border-slate-800/60">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <User className="w-3.5 h-3.5 text-slate-500" /> Lead Investigator:
                    </span>
                    <span className="font-semibold text-slate-200">
                      {caseData.lead_investigator || 'Unassigned'}
                    </span>
                  </div>
                  <div className="flex items-center justify-between pb-2 border-b border-slate-800/60">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Calendar className="w-3.5 h-3.5 text-slate-500" /> Opened:
                    </span>
                    <span className="font-mono text-slate-300">
                      {new Date(caseData.created_at).toLocaleString()}
                    </span>
                  </div>
                  <div className="flex items-center justify-between pb-2 border-b border-slate-800/60">
                    <span className="text-slate-400 flex items-center gap-1.5">
                      <Clock className="w-3.5 h-3.5 text-slate-500" /> Last Updated:
                    </span>
                    <span className="font-mono text-slate-300">
                      {new Date(caseData.updated_at).toLocaleString()}
                    </span>
                  </div>
                  {caseData.closed_at && (
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400">Closed:</span>
                      <span className="font-mono text-indigo-400">
                        {new Date(caseData.closed_at).toLocaleString()}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Quick Metrics Bar */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-1">
                <span className="text-[10px] uppercase font-mono text-slate-400">Linked Entities</span>
                <div className="text-xl font-bold font-mono text-sky-400">{caseData.entities.length}</div>
              </div>
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-1">
                <span className="text-[10px] uppercase font-mono text-slate-400">Findings Snapshots</span>
                <div className="text-xl font-bold font-mono text-indigo-400">{caseData.findings.length}</div>
              </div>
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-1">
                <span className="text-[10px] uppercase font-mono text-slate-400">Notes & Hypotheses</span>
                <div className="text-xl font-bold font-mono text-amber-400">{caseData.notes.length}</div>
              </div>
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 space-y-1">
                <span className="text-[10px] uppercase font-mono text-slate-400">Open Actions</span>
                <div className="text-xl font-bold font-mono text-emerald-400">
                  {caseData.actions.filter((a) => a.status !== 'DONE' && a.status !== 'DISMISSED').length}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: LINKED ENTITIES */}
        {activeTab === 'entities' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">Investigative Entities</h3>
                <p className="text-xs text-slate-400">IPs, Bitcoin Transactions, and Addresses associated with this case</p>
              </div>
              <button
                onClick={() => setShowAddEntity(!showAddEntity)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold shadow-md transition-all"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Link Entity</span>
              </button>
            </div>

            {/* Add Entity Form */}
            {showAddEntity && (
              <form
                onSubmit={handleAddEntity}
                className="p-4 rounded-2xl bg-slate-950 border border-sky-800/60 space-y-3 animate-in fade-in duration-150"
              >
                <div className="text-xs font-bold text-sky-400">Link New Entity to Case</div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                  <div>
                    <label className="block text-slate-400 mb-1">Entity Type</label>
                    <select
                      value={newEntityType}
                      onChange={(e) => setNewEntityType(e.target.value as CaseEntityType)}
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white"
                    >
                      <option value="IP">IP (Peer Node)</option>
                      <option value="TRANSACTION">TRANSACTION (Bitcoin Tx)</option>
                      <option value="ADDRESS">ADDRESS (Bitcoin Script/Wallet)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Entity ID / Value</label>
                    <input
                      type="text"
                      value={newEntityId}
                      onChange={(e) => setNewEntityId(e.target.value)}
                      placeholder="e.g. 192.0.2.1 or tx hash or 1A1zP1..."
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white placeholder-slate-500 font-mono"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Reference Role</label>
                    <select
                      value={newEntityRole}
                      onChange={(e) => setNewEntityRole(e.target.value as ReferenceRole)}
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white"
                    >
                      <option value="PRIMARY">PRIMARY</option>
                      <option value="SUPPORTING">SUPPORTING</option>
                      <option value="CONTEXT">CONTEXT</option>
                      <option value="FOLLOW_UP">FOLLOW_UP</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-slate-400 text-xs mb-1">Investigative Notes (Optional)</label>
                  <input
                    type="text"
                    value={newEntityNotes}
                    onChange={(e) => setNewEntityNotes(e.target.value)}
                    placeholder="Rationale for linking entity..."
                    className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white text-xs placeholder-slate-500"
                  />
                </div>
                <div className="flex justify-end gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => setShowAddEntity(false)}
                    className="px-3 py-1 rounded-lg border border-slate-800 text-slate-400 text-xs hover:bg-slate-800"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!newEntityId.trim()}
                    className="px-3 py-1 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold"
                  >
                    Confirm Link
                  </button>
                </div>
              </form>
            )}

            {/* Entities Table */}
            {caseData.entities.length === 0 ? (
              <div className="p-8 text-center text-slate-500 border border-slate-800 rounded-2xl bg-slate-950/40 space-y-2">
                <LinkIcon className="w-6 h-6 mx-auto text-slate-600" />
                <p className="text-xs">No entities linked to this case yet.</p>
                <p className="text-[11px] text-slate-600">
                  Link an IP, transaction, or address above, or click "Attach to Case" in the Investigation Graph.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-950/60">
                <table className="w-full text-left text-xs">
                  <thead className="bg-investigative-900/80 text-slate-400 font-mono text-[10px] uppercase border-b border-slate-800">
                    <tr>
                      <th className="p-3">Type</th>
                      <th className="p-3">Entity Identifier</th>
                      <th className="p-3">Role</th>
                      <th className="p-3">Cross-Case</th>
                      <th className="p-3">Added Date</th>
                      <th className="p-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {caseData.entities.map((ref) => (
                      <tr key={ref.id} className="hover:bg-slate-900/40 transition-colors">
                        <td className="p-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-sky-950 text-sky-400 border border-sky-800">
                            {ref.entity_type}
                          </span>
                        </td>
                        <td className="p-3 font-mono font-medium text-slate-200">
                          <div className="flex items-center gap-1.5">
                            <span className="truncate max-w-[280px]" title={ref.entity_id}>
                              {ref.entity_id}
                            </span>
                            <button
                              onClick={() => copyToClipboard(ref.entity_id, ref.id)}
                              className="text-slate-500 hover:text-slate-300"
                              title="Copy ID"
                            >
                              {copiedId === ref.id ? (
                                <Check className="w-3 h-3 text-emerald-400" />
                              ) : (
                                <Copy className="w-3 h-3" />
                              )}
                            </button>
                          </div>
                          {ref.notes && (
                            <div className="text-[10px] text-slate-400 italic mt-0.5">{ref.notes}</div>
                          )}
                        </td>
                        <td className="p-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-900 text-slate-300 border border-slate-800">
                            {ref.reference_role}
                          </span>
                        </td>
                        <td className="p-3">
                          {ref.recurrence_count && ref.recurrence_count > 1 ? (
                            <span
                              className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-950/80 text-amber-300 border border-amber-800"
                              title="Cross-case recurrence detects co-occurrence across investigations, not criminal guilt."
                            >
                              <AlertTriangle className="w-3 h-3" />
                              <span>{ref.recurrence_count} Cases</span>
                            </span>
                          ) : (
                            <span className="text-[10px] text-slate-500 font-mono">Isolated</span>
                          )}
                        </td>
                        <td className="p-3 text-[11px] text-slate-400 font-mono">
                          {new Date(ref.added_at).toLocaleDateString()}
                        </td>
                        <td className="p-3 text-right">
                          <div className="flex items-center justify-end gap-2">
                            {/* Inspect in Graph Deep-link */}
                            <button
                              onClick={() => onInspectInGraph(ref.entity_type, ref.entity_id)}
                              className="px-2.5 py-1 rounded-lg bg-sky-950 hover:bg-sky-900 text-sky-300 border border-sky-800 flex items-center gap-1 font-semibold text-[11px] transition-colors"
                              title="Inspect entity in Investigation Graph Workspace"
                            >
                              <Share2 className="w-3 h-3" />
                              <span>Inspect in Graph</span>
                            </button>
                            <button
                              onClick={() => handleRemoveEntity(ref.id)}
                              className="p-1 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-rose-950/40 transition-colors"
                              title="Remove entity reference"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: FINDINGS SNAPSHOTS */}
        {activeTab === 'findings' && (
          <div className="space-y-4">
            <div className="p-3.5 rounded-2xl bg-indigo-950/20 border border-indigo-800/40 flex items-start gap-3">
              <ShieldAlert className="w-4 h-4 text-indigo-400 flex-shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <span className="font-semibold text-indigo-200">Phase 9 Analytical Snapshots:</span>
                <p className="text-indigo-300/80 leading-relaxed text-[11px]">
                  Findings attached to this case preserve the exact priority score, confidence classification, and methodology version active at attachment time. They are strictly immutable.
                </p>
              </div>
            </div>

            {caseData.findings.length === 0 ? (
              <div className="p-8 text-center text-slate-500 border border-slate-800 rounded-2xl bg-slate-950/40 space-y-2">
                <ShieldAlert className="w-6 h-6 mx-auto text-slate-600" />
                <p className="text-xs">No analytical findings attached to this case.</p>
                <p className="text-[11px] text-slate-600">
                  Select an entity in the Investigation Graph and click "Attach to Case" to preserve its Phase 9 scoring snapshot.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {caseData.findings.map((f) => (
                  <div
                    key={f.id}
                    className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800 space-y-3"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-indigo-950 text-indigo-300 border border-indigo-800">
                          {f.finding_type}
                        </span>
                        {f.confidence_band && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-900 text-slate-300 border border-slate-800">
                            {f.confidence_band}
                          </span>
                        )}
                      </div>
                      {f.investigative_priority !== null && (
                        <div className="text-right">
                          <div className="text-[10px] text-slate-500 font-mono">PRIORITY SCORE</div>
                          <div className="text-sm font-bold font-mono text-sky-400">
                            {f.investigative_priority.toFixed(2)} / 100
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="space-y-1">
                      <div className="text-[11px] font-mono text-slate-400">
                        Entity: <span className="text-white font-semibold">{f.entity_id || 'N/A'}</span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">
                        {f.finding_summary || 'No summary available.'}
                      </p>
                    </div>

                    <div className="pt-2 border-t border-slate-800/60 flex items-center justify-between text-[10px] font-mono text-slate-500">
                      <span>Methodology v{f.methodology_version || '1.0.0'}</span>
                      <span>{new Date(f.added_at).toLocaleString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: REFERENCED EVIDENCE */}
        {activeTab === 'evidence' && (
          <div className="space-y-4">
            <div className="p-3.5 rounded-2xl bg-sky-950/20 border border-sky-800/40 flex items-start gap-3">
              <Database className="w-4 h-4 text-sky-400 flex-shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <span className="font-semibold text-sky-200">Authoritative Evidence Preservation:</span>
                <p className="text-sky-300/80 leading-relaxed text-[11px]">
                  Referenced evidence points directly to Phase 3 PostgreSQL source records (blockchain transactions and network observations).
                  Evidence records are authoritative, immutable, and preserved under chain-of-custody provenance IDs.
                </p>
              </div>
            </div>

            {caseData.evidence_references.length === 0 ? (
              <div className="p-8 text-center text-slate-500 border border-slate-800 rounded-2xl bg-slate-950/40 space-y-2">
                <Database className="w-6 h-6 mx-auto text-slate-600" />
                <p className="text-xs">No authoritative evidence records linked yet.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {caseData.evidence_references.map((ev) => (
                  <div
                    key={ev.id}
                    className="p-4 rounded-2xl bg-slate-950/80 border border-slate-800 space-y-2"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${
                            ev.evidence_class === 'OBSERVED'
                              ? 'bg-sky-950 text-sky-300 border-sky-800'
                              : 'bg-purple-950 text-purple-300 border-purple-800'
                          }`}
                        >
                          {ev.evidence_class}
                        </span>
                        <span className="text-xs font-mono font-semibold text-slate-300">
                          {ev.evidence_source}
                        </span>
                      </div>
                      <div className="text-[11px] font-mono text-slate-500">
                        ID: <span className="text-slate-300">{ev.source_record_id}</span>
                      </div>
                    </div>

                    {ev.description && (
                      <p className="text-xs text-slate-300 leading-relaxed">{ev.description}</p>
                    )}

                    <div className="pt-2 border-t border-slate-800/60 flex items-center justify-between text-[10px] font-mono text-slate-500">
                      <span>Provenance IDs: {JSON.stringify(ev.provenance_ids)}</span>
                      <span>Linked {new Date(ev.added_at).toLocaleString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 5: NOTES & HYPOTHESES */}
        {activeTab === 'notes' && (
          <div className="space-y-4">
            {/* Prominent Distinction Banner */}
            <div className="p-3.5 rounded-2xl bg-amber-950/20 border border-amber-800/40 flex items-start gap-3">
              <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <span className="font-semibold text-amber-200">Investigative Hypothesis Distinction:</span>
                <p className="text-amber-300/80 leading-relaxed text-[11px]">
                  Working hypotheses and investigator notes represent investigative reasoning and potential leads.
                  Under strict forensic standards, hypotheses must NEVER be presented as empirical facts or evidence in legal proceedings.
                </p>
              </div>
            </div>

            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white">Investigator Notes & Working Hypotheses</h3>
              <button
                onClick={() => setShowAddNote(!showAddNote)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold shadow-md transition-all"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Add Note / Hypothesis</span>
              </button>
            </div>

            {/* Add Note Form */}
            {showAddNote && (
              <form
                onSubmit={handleAddNote}
                className="p-4 rounded-2xl bg-slate-950 border border-amber-800/60 space-y-3 animate-in fade-in duration-150"
              >
                <div className="text-xs font-bold text-amber-400">Record Note or Hypothesis</div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div>
                    <label className="block text-slate-400 mb-1">Note Type</label>
                    <select
                      value={newNoteType}
                      onChange={(e) => setNewNoteType(e.target.value as NoteType)}
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white"
                    >
                      <option value="OBSERVATION">OBSERVATION (Factual visual/system note)</option>
                      <option value="HYPOTHESIS">HYPOTHESIS (Working theory / assumption)</option>
                      <option value="LEAD">LEAD (Investigative inquiry to pursue)</option>
                      <option value="PROCEDURAL">PROCEDURAL (Administrative / chain of custody)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Author / Officer</label>
                    <input
                      type="text"
                      value={newNoteAuthor}
                      onChange={(e) => setNewNoteAuthor(e.target.value)}
                      placeholder="Investigator name / badge"
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white placeholder-slate-500"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-slate-400 text-xs mb-1">Content</label>
                  <textarea
                    value={newNoteText}
                    onChange={(e) => setNewNoteText(e.target.value)}
                    placeholder="Enter observation or hypothesis..."
                    rows={3}
                    className="w-full px-3 py-2 rounded-lg bg-investigative-900 border border-slate-800 text-white text-xs placeholder-slate-500 resize-none"
                  />
                </div>
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setShowAddNote(false)}
                    className="px-3 py-1 rounded-lg border border-slate-800 text-slate-400 text-xs hover:bg-slate-800"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!newNoteText.trim()}
                    className="px-3 py-1 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold"
                  >
                    Save Note
                  </button>
                </div>
              </form>
            )}

            {/* Notes List */}
            {caseData.notes.length === 0 ? (
              <div className="p-8 text-center text-slate-500 border border-slate-800 rounded-2xl bg-slate-950/40 space-y-2">
                <FileText className="w-6 h-6 mx-auto text-slate-600" />
                <p className="text-xs">No notes or working hypotheses recorded.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {caseData.notes.map((note) => {
                  const isHypothesis = note.note_type === 'HYPOTHESIS';
                  return (
                    <div
                      key={note.id}
                      className={`p-4 rounded-2xl border transition-colors ${
                        isHypothesis
                          ? 'bg-amber-950/15 border-amber-800/60'
                          : 'bg-slate-950/80 border-slate-800'
                      }`}
                    >
                      <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-800/60">
                        <div className="flex items-center gap-2">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border ${
                              isHypothesis
                                ? 'bg-amber-950 text-amber-300 border-amber-800'
                                : 'bg-sky-950 text-sky-300 border-sky-800'
                            }`}
                          >
                            {isHypothesis ? 'WORKING HYPOTHESIS' : note.note_type}
                          </span>
                          <span className="text-xs font-semibold text-slate-300">
                            {note.author || 'Anonymous Investigator'}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-mono text-slate-500">
                            {new Date(note.created_at).toLocaleString()}
                          </span>
                          <button
                            onClick={() => handleDeleteNote(note.id)}
                            className="p-1 rounded text-slate-500 hover:text-rose-400 hover:bg-rose-950/40"
                            title="Delete note"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                      <p className="text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
                        {note.text}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 6: ACTION TRACKER */}
        {activeTab === 'actions' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white">Investigative Actions & Tasks</h3>
                <p className="text-xs text-slate-400">Structured tasks and leads to follow up</p>
              </div>
              <button
                onClick={() => setShowAddAction(!showAddAction)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-md transition-all"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>New Action Task</span>
              </button>
            </div>

            {/* Add Action Form */}
            {showAddAction && (
              <form
                onSubmit={handleAddAction}
                className="p-4 rounded-2xl bg-slate-950 border border-emerald-800/60 space-y-3 animate-in fade-in duration-150"
              >
                <div className="text-xs font-bold text-emerald-400">Create Follow-up Action</div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                  <div className="sm:col-span-2">
                    <label className="block text-slate-400 mb-1">Action Title *</label>
                    <input
                      type="text"
                      value={newActionTitle}
                      onChange={(e) => setNewActionTitle(e.target.value)}
                      placeholder="e.g. Request subpoena for peer ISP registration"
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white placeholder-slate-500"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Priority</label>
                    <select
                      value={newActionPriority}
                      onChange={(e) => setNewActionPriority(e.target.value as ActionPriority)}
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white"
                    >
                      <option value="LOW">LOW</option>
                      <option value="MEDIUM">MEDIUM</option>
                      <option value="HIGH">HIGH</option>
                      <option value="CRITICAL">CRITICAL</option>
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div>
                    <label className="block text-slate-400 mb-1">Assignee</label>
                    <input
                      type="text"
                      value={newActionAssignee}
                      onChange={(e) => setNewActionAssignee(e.target.value)}
                      placeholder="e.g. Officer Raman"
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white placeholder-slate-500"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Description (Optional)</label>
                    <input
                      type="text"
                      value={newActionDesc}
                      onChange={(e) => setNewActionDesc(e.target.value)}
                      placeholder="Specific steps or evidence to examine"
                      className="w-full px-3 py-1.5 rounded-lg bg-investigative-900 border border-slate-800 text-white placeholder-slate-500"
                    />
                  </div>
                </div>
                <div className="flex justify-end gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => setShowAddAction(false)}
                    className="px-3 py-1 rounded-lg border border-slate-800 text-slate-400 text-xs hover:bg-slate-800"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!newActionTitle.trim()}
                    className="px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                  >
                    Create Action
                  </button>
                </div>
              </form>
            )}

            {/* Actions List */}
            {caseData.actions.length === 0 ? (
              <div className="p-8 text-center text-slate-500 border border-slate-800 rounded-2xl bg-slate-950/40 space-y-2">
                <CheckCircle2 className="w-6 h-6 mx-auto text-slate-600" />
                <p className="text-xs">No action tasks assigned yet.</p>
              </div>
            ) : (
              <div className="space-y-2.5">
                {caseData.actions.map((act) => {
                  const isDone = act.status === 'DONE';
                  return (
                    <div
                      key={act.id}
                      className={`p-3.5 rounded-2xl border flex items-center justify-between gap-4 transition-colors ${
                        isDone
                          ? 'bg-slate-950/40 border-slate-800/60 opacity-60'
                          : 'bg-slate-950/80 border-slate-800'
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        <button
                          onClick={() => handleToggleActionStatus(act.id, act.status)}
                          className={`w-5 h-5 rounded-lg border flex items-center justify-center transition-colors ${
                            isDone
                              ? 'bg-emerald-600 border-emerald-500 text-white'
                              : 'border-slate-700 hover:border-slate-500 bg-slate-900'
                          }`}
                        >
                          {isDone && <Check className="w-3.5 h-3.5" />}
                        </button>
                        <div className="space-y-0.5">
                          <div
                            className={`text-xs font-semibold ${
                              isDone ? 'line-through text-slate-400' : 'text-white'
                            }`}
                          >
                            {act.title}
                          </div>
                          {act.description && (
                            <div className="text-[11px] text-slate-400">{act.description}</div>
                          )}
                        </div>
                      </div>

                      <div className="flex items-center gap-2.5 flex-shrink-0 text-xs">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                            act.priority === 'CRITICAL'
                              ? 'bg-rose-950 text-rose-300 border border-rose-800'
                              : act.priority === 'HIGH'
                              ? 'bg-amber-950 text-amber-300 border border-amber-800'
                              : 'bg-slate-900 text-slate-400 border border-slate-800'
                          }`}
                        >
                          {act.priority}
                        </span>
                        {act.assigned_to && (
                          <span className="text-[11px] text-slate-300 flex items-center gap-1 font-mono">
                            <User className="w-3 h-3 text-slate-500" /> {act.assigned_to}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 7: AUDIT TIMELINE */}
        {activeTab === 'timeline' && (
          <div className="space-y-4">
            <div className="p-3.5 rounded-2xl bg-slate-950/80 border border-slate-800 flex items-start gap-3">
              <History className="w-4 h-4 text-sky-400 flex-shrink-0 mt-0.5" />
              <div className="text-xs space-y-1">
                <span className="font-semibold text-slate-200">Investigation Audit Trail:</span>
                <p className="text-slate-400 leading-relaxed text-[11px]">
                  All workflow actions are chronologically logged with exact system audit timestamps.
                  These timestamps represent investigator workflow operations and must not be confused with blockchain block times or network packet telemetry.
                </p>
              </div>
            </div>

            {caseData.activity_events.length === 0 ? (
              <div className="p-8 text-center text-slate-500 border border-slate-800 rounded-2xl bg-slate-950/40">
                No activity logged yet.
              </div>
            ) : (
              <div className="relative pl-6 border-l-2 border-slate-800 space-y-6">
                {caseData.activity_events.map((ev) => (
                  <div key={ev.id} className="relative group">
                    {/* Dot */}
                    <div className="absolute -left-[31px] top-1 w-3 h-3 rounded-full bg-sky-500 border-2 border-investigative-950 group-hover:scale-125 transition-transform" />
                    <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800/80 space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-900 text-sky-400 border border-slate-800">
                          {ev.event_type}
                        </span>
                        <span className="text-[10px] font-mono text-slate-500">
                          {new Date(ev.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300">{ev.description}</p>
                      {ev.actor && (
                        <div className="text-[10px] text-slate-500 font-mono">Actor: {ev.actor}</div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
