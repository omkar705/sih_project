/**
 * Attach Entity / Finding to Case Modal.
 * 
 * Allows investigator to link graph entities or Phase 9 intelligence findings
 * to an existing active investigation case.
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 */

import React, { useState, useEffect } from 'react';
import { X, FolderPlus, Link as LinkIcon, AlertCircle, Check, Loader2, Shield } from 'lucide-react';
import { CaseEntityType, InvestigationCase, ReferenceRole } from '../../types/cases';
import { casesApi } from '../../services/casesApi';

interface AttachToCaseModalProps {
  isOpen: boolean;
  onClose: () => void;
  entityType: CaseEntityType;
  entityId: string;
  findingSnapshot?: {
    findingType: string;
    sourceId: string;
    investigativePriority: number;
    confidenceBand?: string;
    methodologyVersion?: string;
    summary?: string;
    evidenceReferences?: Record<string, unknown>;
  };
  onAttached?: (caseNumber: string) => void;
}

export const AttachToCaseModal: React.FC<AttachToCaseModalProps> = ({
  isOpen,
  onClose,
  entityType,
  entityId,
  findingSnapshot,
  onAttached,
}) => {
  const [cases, setCases] = useState<InvestigationCase[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string>('');
  const [referenceRole, setReferenceRole] = useState<ReferenceRole>('PRIMARY');
  const [investigatorNote, setInvestigatorNote] = useState('');
  const [loadingCases, setLoadingCases] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;

    let isMounted = true;
    const fetchActiveCases = async () => {
      setLoadingCases(true);
      setError(null);
      try {
        const res = await casesApi.listCases({ status: 'ACTIVE', limit: 50 });
        if (isMounted) {
          setCases(res.items);
          if (res.items.length > 0) {
            setSelectedCaseId(res.items[0].id);
          }
        }
      } catch (err: unknown) {
        if (isMounted) {
          const e = err as { message?: string };
          setError(e.message || 'Failed to fetch active cases.');
        }
      } finally {
        if (isMounted) setLoadingCases(false);
      }
    };

    fetchActiveCases();

    return () => {
      isMounted = false;
    };
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCaseId) {
      setError('Please select an active investigation case.');
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      // 1. Link entity
      await casesApi.addEntity(selectedCaseId, {
        entity_type: entityType,
        entity_id: entityId,
        reference_role: referenceRole,
        notes: investigatorNote.trim() || undefined,
      });

      // 2. If findingSnapshot is provided, also freeze finding snapshot
      if (findingSnapshot) {
        await casesApi.addFinding(selectedCaseId, {
          finding_type: findingSnapshot.findingType,
          source_id: findingSnapshot.sourceId,
          entity_type: entityType,
          entity_id: entityId,
          investigative_priority: findingSnapshot.investigativePriority,
          confidence_band: findingSnapshot.confidenceBand,
          methodology_version: findingSnapshot.methodologyVersion,
          finding_summary: findingSnapshot.summary,
          evidence_references: findingSnapshot.evidenceReferences,
        });
      }

      const selectedCase = cases.find((c) => c.id === selectedCaseId);
      const cNum = selectedCase ? selectedCase.case_number : 'Case';
      setSuccessMsg(`Entity attached to ${cNum} successfully.`);

      if (onAttached && selectedCase) {
        onAttached(selectedCase.case_number);
      }

      setTimeout(() => {
        setSuccessMsg(null);
        onClose();
      }, 1200);
    } catch (err: unknown) {
      const e = err as { response?: { data?: { error?: { message?: string } } }; message?: string };
      setError(e.response?.data?.error?.message || e.message || 'Failed to attach entity to case.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-in fade-in duration-150">
      <div className="relative w-full max-w-md rounded-2xl bg-investigative-900 border border-slate-800 shadow-2xl p-6 text-slate-100 space-y-5">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-950 border border-indigo-800/80 flex items-center justify-center text-indigo-400">
              <FolderPlus className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white tracking-wide">Attach to Investigation Case</h2>
              <p className="text-[11px] text-slate-400">Add referenced entity to persistent case dossier</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Entity Card */}
        <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 flex items-center justify-between">
          <div className="space-y-0.5">
            <div className="text-[10px] font-mono text-slate-400 uppercase tracking-wider">Target Entity</div>
            <div className="text-xs font-mono font-bold text-sky-400 truncate max-w-[280px]">
              {entityId}
            </div>
          </div>
          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-sky-950 text-sky-300 border border-sky-800">
            {entityType}
          </span>
        </div>

        {/* Phase 9 Snapshot Included Notice */}
        {findingSnapshot && (
          <div className="p-2.5 rounded-xl bg-indigo-950/30 border border-indigo-800/50 text-[11px] text-indigo-300 flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-indigo-400" />
              <span>Phase 9 Priority Snapshot:</span>
            </div>
            <span className="font-mono font-bold text-indigo-200">
              {findingSnapshot.investigativePriority.toFixed(2)}{findingSnapshot.confidenceBand ? ` (${findingSnapshot.confidenceBand})` : ''}
            </span>
          </div>
        )}

        {error && (
          <div className="p-3 rounded-xl bg-rose-950/30 border border-rose-800/50 text-xs text-rose-300 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {successMsg && (
          <div className="p-3 rounded-xl bg-emerald-950/30 border border-emerald-800/50 text-xs text-emerald-300 flex items-center gap-2">
            <Check className="w-4 h-4 text-emerald-400 flex-shrink-0" />
            <span>{successMsg}</span>
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div>
            <label className="block text-slate-300 font-medium mb-1">
              Select Active Case <span className="text-rose-400">*</span>
            </label>
            {loadingCases ? (
              <div className="flex items-center gap-2 py-2 text-slate-400">
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Loading active cases...</span>
              </div>
            ) : cases.length === 0 ? (
              <div className="p-3 rounded-xl bg-slate-950 text-slate-400 border border-slate-800 text-center">
                No active cases found. Please create a case first from the Case Workspace.
              </div>
            ) : (
              <select
                value={selectedCaseId}
                onChange={(e) => setSelectedCaseId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-sky-500 transition-colors cursor-pointer"
              >
                {cases.map((c) => (
                  <option key={c.id} value={c.id}>
                    [{c.case_number}] {c.title} ({c.workflow_priority})
                  </option>
                ))}
              </select>
            )}
          </div>

          <div>
            <label className="block text-slate-300 font-medium mb-1">Investigative Reference Role</label>
            <select
              value={referenceRole}
              onChange={(e) => setReferenceRole(e.target.value as ReferenceRole)}
              className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white focus:outline-none focus:border-sky-500 transition-colors cursor-pointer"
            >
              <option value="PRIMARY">PRIMARY (Primary focus of inquiry)</option>
              <option value="SUPPORTING">SUPPORTING (Supporting corroborative entity)</option>
              <option value="CONTEXT">CONTEXT (Background infrastructure / telemetry context)</option>
              <option value="FOLLOW_UP">FOLLOW_UP (Entity flagged for subsequent follow-up)</option>
            </select>
          </div>

          <div>
            <label className="block text-slate-300 font-medium mb-1">Attachment Note (Optional)</label>
            <textarea
              value={investigatorNote}
              onChange={(e) => setInvestigatorNote(e.target.value)}
              placeholder="Why this entity is being linked to this case..."
              rows={2}
              className="w-full px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 text-white placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors resize-none"
              maxLength={1000}
            />
          </div>

          {/* Action Buttons */}
          <div className="flex items-center justify-end gap-2.5 pt-2 border-t border-slate-800">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl border border-slate-800 text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 font-medium transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || !selectedCaseId || cases.length === 0}
              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold flex items-center gap-1.5 shadow-lg shadow-indigo-600/20 transition-all"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Attaching...</span>
                </>
              ) : (
                <>
                  <LinkIcon className="w-3.5 h-3.5" />
                  <span>Attach to Case</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
