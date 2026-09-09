/**
 * Phase 11 Investigation Workspace Types.
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 * 
 * NON-NEGOTIABLE FORENSIC AXIOMS:
 * 1. Case priority is workflow urgency, NOT probability of guilt.
 * 2. Investigator notes & hypotheses must NEVER be represented as verified evidence.
 * 3. Cross-case recurrence indicates co-occurrence, NOT criminal association or identity.
 * 4. Ground truth remains completely isolated from operational case data.
 */

export type CaseStatus = 'ACTIVE' | 'ARCHIVED' | 'CLOSED';

export type CaseWorkflowPriority = 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';

export type CaseEntityType = 'IP' | 'TRANSACTION' | 'ADDRESS';

export type ReferenceRole = 
  | 'PRIMARY'
  | 'SUPPORTING'
  | 'CONTEXT'
  | 'FOLLOW_UP';

export type EvidenceClass = 
  | 'OBSERVED'
  | 'DERIVED'
  | 'INFERRED'
  | 'HYPOTHESIZED';

export type NoteType = 
  | 'OBSERVATION'
  | 'HYPOTHESIS'
  | 'LEAD'
  | 'PROCEDURAL';

export type ActionStatus = 
  | 'TODO'
  | 'IN_PROGRESS'
  | 'BLOCKED'
  | 'DONE'
  | 'DISMISSED';

export type ActionPriority = 
  | 'LOW'
  | 'MEDIUM'
  | 'HIGH'
  | 'CRITICAL';

export interface InvestigationCase {
  id: string;
  case_number: string;
  title: string;
  summary: string | null;
  status: CaseStatus;
  workflow_priority: CaseWorkflowPriority;
  lead_investigator: string | null;
  tags: string[];
  created_at: string;
  updated_at: string;
  closed_at: string | null;
  entity_count?: number;
  finding_count?: number;
  note_count?: number;
  open_action_count?: number;
}

export interface CaseEntityReference {
  id: string;
  case_id: string;
  entity_type: CaseEntityType;
  entity_id: string;
  reference_role: ReferenceRole;
  notes: string | null;
  added_at: string;
  added_by: string | null;
  recurrence_count?: number;
}

export interface CaseFindingReference {
  id: string;
  case_id: string;
  finding_type: string;
  source_id: string;
  entity_type: string | null;
  entity_id: string | null;
  investigative_priority: number | null;
  confidence_band: string | null;
  methodology_version: string | null;
  finding_summary: string | null;
  evidence_references: Record<string, unknown> | null;
  added_at: string;
  added_by: string | null;
}

export interface CaseEvidenceReference {
  id: string;
  case_id: string;
  evidence_class: EvidenceClass;
  evidence_source: string;
  source_record_id: string;
  description: string | null;
  provenance_ids: number[];
  added_at: string;
  added_by: string | null;
}

export interface CaseNote {
  id: string;
  case_id: string;
  note_type: NoteType;
  text: string;
  author: string | null;
  linked_entity_type: string | null;
  linked_entity_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface CaseAction {
  id: string;
  case_id: string;
  title: string;
  description: string | null;
  priority: ActionPriority;
  status: ActionStatus;
  assigned_to: string | null;
  due_date: string | null;
  linked_entity_type: string | null;
  linked_entity_id: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface CaseActivityEvent {
  id: string;
  case_id: string;
  event_type: string;
  description: string;
  actor: string | null;
  event_metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface CaseDetail extends InvestigationCase {
  entities: CaseEntityReference[];
  findings: CaseFindingReference[];
  evidence_references: CaseEvidenceReference[];
  notes: CaseNote[];
  actions: CaseAction[];
  activity_events: CaseActivityEvent[];
}

export interface CaseListResponse {
  total_count: number;
  limit: number;
  offset: number;
  items: InvestigationCase[];
}

export interface CaseReferenceSummary {
  id: string;
  case_number: string;
  title: string;
  status: CaseStatus;
  workflow_priority: CaseWorkflowPriority;
}

export interface RecurringEntityItem {
  entity_type: CaseEntityType;
  entity_id: string;
  case_count: number;
  cases: CaseReferenceSummary[];
  disclaimer: string;
}

export interface RecurringEntitiesResponse {
  total_count: number;
  min_cases: number;
  items: RecurringEntityItem[];
}

export interface CrossCaseSummary {
  entity_type: CaseEntityType;
  entity_id: string;
  case_count: number;
  cases: CaseReferenceSummary[];
  disclaimer: string;
}

export interface CreateCaseRequest {
  title: string;
  summary?: string;
  workflow_priority?: CaseWorkflowPriority;
  lead_investigator?: string;
  tags?: string[];
}

export interface UpdateCaseRequest {
  title?: string;
  summary?: string;
  status?: CaseStatus;
  workflow_priority?: CaseWorkflowPriority;
  lead_investigator?: string;
  tags?: string[];
}

export interface AddEntityRequest {
  entity_type: CaseEntityType;
  entity_id: string;
  reference_role?: ReferenceRole;
  notes?: string;
}

export interface AddFindingRequest {
  finding_type: string;
  source_id: string;
  entity_type?: string;
  entity_id?: string;
  investigative_priority?: number;
  confidence_band?: string;
  methodology_version?: string;
  finding_summary?: string;
  evidence_references?: Record<string, unknown>;
}

export interface AddEvidenceRequest {
  evidence_class?: EvidenceClass;
  evidence_source: string;
  source_record_id: string;
  description?: string;
  provenance_ids?: number[];
}

export interface AddNoteRequest {
  note_type?: NoteType;
  text: string;
  author?: string;
  linked_entity_type?: string;
  linked_entity_id?: string;
}

export interface UpdateNoteRequest {
  text?: string;
  note_type?: NoteType;
}

export interface CreateActionRequest {
  title: string;
  description?: string;
  priority?: ActionPriority;
  assigned_to?: string;
  due_date?: string;
  linked_entity_type?: string;
  linked_entity_id?: string;
}

export interface UpdateActionRequest {
  title?: string;
  description?: string;
  priority?: ActionPriority;
  status?: ActionStatus;
  assigned_to?: string;
  due_date?: string;
}
