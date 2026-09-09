/**
 * API client service for Phase 10 Investigative Intelligence.
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 */

import { apiClient } from './api';
import {
  EntityIntelligence,
  EntityPriority,
  EntitySearchResponse,
  GraphNeighborhood,
  GraphPathResponse,
  InvestigativeExplanation,
  PrioritiesListResponse,
  TimelineData,
} from '../types/investigation';

export const investigationApi = {
  /**
   * Fetch 1-hop or 2-hop structured graph neighborhood for an entity.
   */
  async getEntityGraph(
    entityType: string,
    entityId: string,
    hops: number = 1
  ): Promise<GraphNeighborhood> {
    const response = await apiClient.get<GraphNeighborhood>(
      `/investigations/entities/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}/graph`,
      { params: { hops } }
    );
    return response.data;
  },

  /**
   * Fetch consolidated investigative priority details.
   */
  async getEntityPriority(
    entityType: string,
    entityId: string
  ): Promise<EntityPriority> {
    const response = await apiClient.get<EntityPriority>(
      `/investigations/priorities/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}`
    );
    return response.data;
  },

  /**
   * Fetch consolidated multi-phase entity intelligence.
   */
  async getEntityIntelligence(
    entityType: string,
    entityId: string
  ): Promise<EntityIntelligence> {
    const response = await apiClient.get<EntityIntelligence>(
      `/investigations/entities/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}`
    );
    return response.data;
  },

  /**
   * Fetch math-grounded 7-point forensic explanation.
   */
  async getEntityExplanation(
    entityType: string,
    entityId: string
  ): Promise<InvestigativeExplanation> {
    const response = await apiClient.get<InvestigativeExplanation>(
      `/investigations/entities/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}/explanations`
    );
    return response.data;
  },

  /**
   * Fetch chronological event timeline.
   */
  async getEntityTimeline(
    entityType: string,
    entityId: string,
    limit: number = 50
  ): Promise<TimelineData> {
    const response = await apiClient.get<TimelineData>(
      `/investigations/entities/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}/timeline`,
      { params: { limit } }
    );
    return response.data;
  },

  /**
   * List prioritized entities sorted deterministically by priority score.
   */
  async listPriorities(params?: {
    entity_type?: string;
    priority_band?: string;
    limit?: number;
    offset?: number;
  }): Promise<PrioritiesListResponse> {
    const response = await apiClient.get<PrioritiesListResponse>(
      '/investigations/priorities',
      { params: { limit: 50, ...params } }
    );
    return response.data;
  },

  /**
   * Investigate bounded relationship path between two entities.
   */
  async findGraphPath(
    sourceType: string,
    sourceId: string,
    targetType: string,
    targetId: string,
    maxHops: number = 4
  ): Promise<GraphPathResponse> {
    const response = await apiClient.get<GraphPathResponse>(
      '/investigations/paths',
      {
        params: {
          source_type: sourceType,
          source_id: sourceId,
          target_type: targetType,
          target_id: targetId,
          max_hops: maxHops,
        },
      }
    );
    return response.data;
  },

  /**
   * Fast deterministic entity search across IPs, TXs, and Addresses.
   */
  async searchEntities(query: string, limit: number = 15): Promise<EntitySearchResponse> {
    const response = await apiClient.get<EntitySearchResponse>(
      '/investigations/search',
      { params: { query, limit } }
    );
    return response.data;
  },

  /**
   * Trigger a new intelligence evaluation run.
   */
  async triggerPriorityRun(): Promise<{ id: string; status: string }> {
    const response = await apiClient.post<{ id: string; status: string }>(
      '/investigations/runs',
      {}
    );
    return response.data;
  },
};
