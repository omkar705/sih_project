/**
 * API client service for Phase 11 Investigation Workspace.
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 */

import { apiClient } from './api';
import {
  InvestigationCase,
  CaseDetail,
  CaseListResponse,
  CaseEntityReference,
  CaseFindingReference,
  CaseEvidenceReference,
  CaseNote,
  CaseAction,
  CaseActivityEvent,
  RecurringEntitiesResponse,
  CrossCaseSummary,
  CreateCaseRequest,
  UpdateCaseRequest,
  AddEntityRequest,
  AddFindingRequest,
  AddEvidenceRequest,
  AddNoteRequest,
  UpdateNoteRequest,
  CreateActionRequest,
  UpdateActionRequest,
} from '../types/cases';

export const casesApi = {
  /**
   * List cases with optional filtering, search, and pagination.
   */
  async listCases(params?: {
    status?: string;
    workflow_priority?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<CaseListResponse> {
    const response = await apiClient.get<CaseListResponse>('/cases', { params });
    return response.data;
  },

  /**
   * Get single case by ID with all embedded references, notes, actions, and events.
   */
  async getCase(caseId: string): Promise<CaseDetail> {
    const response = await apiClient.get<CaseDetail>(`/cases/${encodeURIComponent(caseId)}`);
    return response.data;
  },

  /**
   * Create a new investigation case.
   */
  async createCase(data: CreateCaseRequest): Promise<InvestigationCase> {
    const response = await apiClient.post<InvestigationCase>('/cases', data);
    return response.data;
  },

  /**
   * Update case details, status, or workflow priority.
   */
  async updateCase(caseId: string, data: UpdateCaseRequest): Promise<InvestigationCase> {
    const response = await apiClient.patch<InvestigationCase>(
      `/cases/${encodeURIComponent(caseId)}`,
      data
    );
    return response.data;
  },

  /**
   * Delete or archive a case (safe cascade on case records only).
   */
  async deleteCase(caseId: string): Promise<{ deleted: boolean; case_id: string }> {
    const response = await apiClient.delete<{ deleted: boolean; case_id: string }>(
      `/cases/${encodeURIComponent(caseId)}`
    );
    return response.data;
  },

  /**
   * Link an entity to a case.
   */
  async addEntity(caseId: string, data: AddEntityRequest): Promise<CaseEntityReference> {
    const response = await apiClient.post<CaseEntityReference>(
      `/cases/${encodeURIComponent(caseId)}/entities`,
      data
    );
    return response.data;
  },

  /**
   * Remove an entity reference from a case.
   */
  async removeEntity(caseId: string, referenceId: string): Promise<{ deleted: boolean }> {
    const response = await apiClient.delete<{ deleted: boolean }>(
      `/cases/${encodeURIComponent(caseId)}/entities/${encodeURIComponent(referenceId)}`
    );
    return response.data;
  },

  /**
   * Attach a Phase 9 analytical finding snapshot to a case.
   */
  async addFinding(caseId: string, data: AddFindingRequest): Promise<CaseFindingReference> {
    const response = await apiClient.post<CaseFindingReference>(
      `/cases/${encodeURIComponent(caseId)}/findings`,
      data
    );
    return response.data;
  },

  /**
   * Reference authoritative Phase 3 evidence in a case.
   */
  async addEvidence(caseId: string, data: AddEvidenceRequest): Promise<CaseEvidenceReference> {
    const response = await apiClient.post<CaseEvidenceReference>(
      `/cases/${encodeURIComponent(caseId)}/evidence`,
      data
    );
    return response.data;
  },

  /**
   * Add an investigator note or working hypothesis.
   */
  async addNote(caseId: string, data: AddNoteRequest): Promise<CaseNote> {
    const response = await apiClient.post<CaseNote>(
      `/cases/${encodeURIComponent(caseId)}/notes`,
      data
    );
    return response.data;
  },

  /**
   * Update an existing note.
   */
  async updateNote(
    caseId: string,
    noteId: string,
    data: UpdateNoteRequest
  ): Promise<CaseNote> {
    const response = await apiClient.patch<CaseNote>(
      `/cases/${encodeURIComponent(caseId)}/notes/${encodeURIComponent(noteId)}`,
      data
    );
    return response.data;
  },

  /**
   * Delete a note.
   */
  async deleteNote(caseId: string, noteId: string): Promise<{ deleted: boolean }> {
    const response = await apiClient.delete<{ deleted: boolean }>(
      `/cases/${encodeURIComponent(caseId)}/notes/${encodeURIComponent(noteId)}`
    );
    return response.data;
  },

  /**
   * Create an action task for follow-up investigation.
   */
  async createAction(caseId: string, data: CreateActionRequest): Promise<CaseAction> {
    const response = await apiClient.post<CaseAction>(
      `/cases/${encodeURIComponent(caseId)}/actions`,
      data
    );
    return response.data;
  },

  /**
   * Update an action's status, priority, or assignee.
   */
  async updateAction(
    caseId: string,
    actionId: string,
    data: UpdateActionRequest
  ): Promise<CaseAction> {
    const response = await apiClient.patch<CaseAction>(
      `/cases/${encodeURIComponent(caseId)}/actions/${encodeURIComponent(actionId)}`,
      data
    );
    return response.data;
  },

  /**
   * Delete an action.
   */
  async deleteAction(caseId: string, actionId: string): Promise<{ deleted: boolean }> {
    const response = await apiClient.delete<{ deleted: boolean }>(
      `/cases/${encodeURIComponent(caseId)}/actions/${encodeURIComponent(actionId)}`
    );
    return response.data;
  },

  /**
   * Fetch complete case audit activity timeline.
   */
  async getTimeline(caseId: string): Promise<CaseActivityEvent[]> {
    const response = await apiClient.get<CaseActivityEvent[]>(
      `/cases/${encodeURIComponent(caseId)}/timeline`
    );
    return response.data;
  },

  /**
   * Get recurring entities appearing across multiple investigations.
   */
  async getRecurringEntities(minCases: number = 2): Promise<RecurringEntitiesResponse> {
    const response = await apiClient.get<RecurringEntitiesResponse>(
      '/cases/cross-case/recurring',
      { params: { min_cases: minCases } }
    );
    return response.data;
  },

  /**
   * Get all cases that reference a specific entity.
   */
  async getEntityCases(entityType: string, entityId: string): Promise<CrossCaseSummary> {
    const response = await apiClient.get<CrossCaseSummary>(
      `/cases/cross-case/entities/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}`
    );
    return response.data;
  },
};
