/**
 * Typed domain interfaces for Phase 10 Investigation Graph & Intelligence UI.
 * 
 * SIH 26146 — NTRO
 * Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
 */

export type EntityType = 'IP' | 'TRANSACTION' | 'ADDRESS';

export type EpistemicStatus = 'OBSERVED' | 'DERIVED' | 'INFERRED' | 'HYPOTHESIZED';

export type PriorityBand = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export type VisualMode = 'NORMAL' | 'PRIORITY' | 'ANOMALY' | 'TEMPORAL' | 'EVIDENCE';

export interface GraphNode {
  id: string;
  label: string;
  type: EntityType;
  priority_score?: number;
  priority_band?: PriorityBand;
  anomaly_score?: number;
  anomaly_signal?: boolean;
  epistemic_status: EpistemicStatus | string;
  country?: string;
  asn?: string;
  timestamp?: string;
  attributes: Record<string, any>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  relationship_type: string;
  evidence_class: 'OBSERVED' | 'DERIVED' | string;
  weight: number;
  timestamp?: string;
  correlation_id?: string;
  txid?: string;
  provenance_id?: number;
  epistemic_status: EpistemicStatus | string;
  caveats?: string;
  attributes: Record<string, any>;
}

export interface GraphNeighborhood {
  entity_type: string;
  entity_id: string;
  hops: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface EntityPriority {
  entity_type: EntityType;
  entity_id: string;
  priority_score: number;
  priority_band: PriorityBand;
  rank?: number;
  priority_rank?: number;
  methodology_version?: string;
  contributing_signals?: Record<string, number>;
  subsystem_scores?: Record<string, number>;
  active_subsystems_count?: number;
  independent_evidence_count?: number;
  total_signals_count?: number;
  confidence_score?: number;
  confidence_band?: string;
  corroboration_factor?: number;
  explanation_narrative?: string;
  uncertainty_summary?: any;
  suggested_actions?: string[];
  supporting_provenance_ids?: number[];
  deterministic_priority_key?: string;
  evaluated_at?: string;
  created_at?: string;
}

export interface PrioritiesListResponse {
  total_count: number;
  limit: number;
  offset: number;
  run_id?: string;
  items: Array<{
    id?: string;
    entity_type: EntityType;
    entity_id: string;
    priority_score: number;
    priority_band: PriorityBand;
    priority_rank?: number;
    rank?: number;
    subsystem_scores?: Record<string, number>;
    active_subsystems_count?: number;
    independent_evidence_count?: number;
    confidence_score?: number;
    confidence_band?: string;
    created_at?: string;
  }>;
}

export interface InvestigativeExplanation {
  entity_type: EntityType;
  entity_id: string;
  narrative_summary: string;
  math_grounding?: Record<string, any>;
  contributing_subsystems?: Record<string, any>;
  contributing_signals?: any[];
  contributing_signals_breakdown?: Record<string, any>;
  corroboration_statement?: string;
  evidence_summary?: any;
  uncertainty_statement: string;
  recommended_actions: string[];
  created_at: string;
}

export interface EntityIntelligence {
  entity_type: EntityType;
  entity_id: string;
  priority?: EntityPriority;
  explanation?: InvestigativeExplanation;
  core_metrics: Record<string, any>;
  ml_anomaly?: Record<string, any>;
  temporal_summary?: Record<string, any>;
  graph_summary?: Record<string, any>;
  correlations_summary?: Record<string, any>;
}

export interface TimelineEvent {
  id: string;
  timestamp: string;
  event_type: string;
  evidence_class: string;
  description: string;
  source_table: string;
  details: Record<string, any>;
}

export interface TimelineData {
  entity_type: string;
  entity_id: string;
  total_events: number;
  events: TimelineEvent[];
}

export interface GraphPathStep {
  step_number: number;
  from_node_id: string;
  edge_id: string;
  relationship_type: string;
  evidence_class: string;
  to_node_id: string;
}

export interface GraphPathResponse {
  source_type: string;
  source_id: string;
  target_type: string;
  target_id: string;
  found: boolean;
  path_length: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
  steps: GraphPathStep[];
  disclaimer: string;
}

export interface EntitySearchItem {
  entity_type: EntityType;
  entity_id: string;
  label: string;
  priority_band?: PriorityBand;
  priority_score?: number;
  has_anomaly: boolean;
  attributes: Record<string, any>;
}

export interface EntitySearchResponse {
  query: string;
  results_count: number;
  items: EntitySearchItem[];
}

export interface InvestigationFilterState {
  entityTypes: Set<EntityType>;
  evidenceClasses: Set<string>;
  priorityBands: Set<PriorityBand>;
  onlyAnomaly: boolean;
  relationshipTypes: Set<string>;
}
