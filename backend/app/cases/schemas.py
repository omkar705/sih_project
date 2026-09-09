"""Pydantic schemas for Phase 11 Investigation Workspace + Case Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class CaseStatus(str, Enum):
    OPEN = "OPEN"
    ON_HOLD = "ON_HOLD"
    CLOSED = "CLOSED"
    ARCHIVED = "ARCHIVED"


class CasePriority(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ReferenceRole(str, Enum):
    PRIMARY = "PRIMARY"
    SUPPORTING = "SUPPORTING"
    CONTEXT = "CONTEXT"
    FOLLOW_UP = "FOLLOW_UP"


class NoteType(str, Enum):
    OBSERVATION = "OBSERVATION"
    HYPOTHESIS = "HYPOTHESIS"
    QUESTION = "QUESTION"
    ACTION = "ACTION"
    DECISION = "DECISION"


class ActionStatus(str, Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"
    CANCELLED = "CANCELLED"


class ActionPriority(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


# =============================================================================
# Request Schemas
# =============================================================================

class CreateCaseRequest(BaseModel):
    """Payload to open a new investigation case."""
    title: str = Field(..., min_length=3, max_length=255, description="Case title")
    description: Optional[str] = Field(None, max_length=5000, description="Overview of investigation scope")
    priority: CasePriority = Field(default=CasePriority.MEDIUM, description="Workflow urgency triage priority")
    tags: List[str] = Field(default_factory=list, description="Categorization tags")
    created_by: str = Field(default="investigator", min_length=1, max_length=100)


class UpdateCaseRequest(BaseModel):
    """Payload to update an investigation case."""
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=5000)
    status: Optional[CaseStatus] = None
    priority: Optional[CasePriority] = None
    tags: Optional[List[str]] = None


class CaseEntityReferenceCreateRequest(BaseModel):
    """Payload to link an entity (IP, Transaction, Address) to a case."""
    entity_type: str = Field(..., min_length=1, max_length=50, description="Entity type: IP, TRANSACTION, ADDRESS")
    entity_id: str = Field(..., min_length=1, max_length=128, description="Canonical entity ID e.g. ip:192.0.2.1")
    reference_role: ReferenceRole = Field(default=ReferenceRole.SUPPORTING, description="Role in investigation")
    investigator_note: Optional[str] = Field(None, max_length=2000, description="Investigator note on relevance")
    added_by: str = Field(default="investigator", min_length=1, max_length=100)


class CaseFindingReferenceCreateRequest(BaseModel):
    """Payload to freeze and attach an analytical finding snapshot to a case."""
    finding_type: str = Field(..., min_length=1, max_length=50, description="PRIORITY_EVALUATION, ML_ANOMALY, etc.")
    source_id: str = Field(..., min_length=1, max_length=128, description="ID of source finding/evaluation")
    entity_type: str = Field(..., min_length=1, max_length=50)
    entity_id: str = Field(..., min_length=1, max_length=128)
    investigative_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Snapshot score (0-100)")
    confidence_band: Optional[str] = Field(None, max_length=30)
    methodology_version: str = Field(default="1.0.0", max_length=50)
    source_run_id: Optional[uuid.UUID] = None
    finding_summary: str = Field(..., min_length=1, max_length=2000)
    evidence_references: Optional[Dict[str, Any]] = None
    added_by: str = Field(default="investigator", min_length=1, max_length=100)


class CaseEvidenceReferenceCreateRequest(BaseModel):
    """Payload to link an evidence reference to a case."""
    evidence_class: str = Field(..., min_length=1, max_length=50, description="OBSERVED, DERIVED, INFERRED, HYPOTHESIZED")
    evidence_source: str = Field(..., min_length=1, max_length=50, description="NETWORK_OBSERVATION, BLOCKCHAIN_TRANSACTION, etc.")
    source_record_id: str = Field(..., min_length=1, max_length=128)
    evidence_timestamp: Optional[datetime] = None
    description: str = Field(..., min_length=1, max_length=2000)
    provenance_ids: Optional[List[int]] = Field(default_factory=list)
    added_by: str = Field(default="investigator", min_length=1, max_length=100)


class CaseNoteCreateRequest(BaseModel):
    """Payload to create an investigator-authored note or hypothesis."""
    note_type: NoteType = Field(default=NoteType.OBSERVATION, description="OBSERVATION, HYPOTHESIS, QUESTION, ACTION, DECISION")
    text: str = Field(..., min_length=1, max_length=10000, description="Note body text")
    author: str = Field(default="investigator", min_length=1, max_length=100)
    linked_entity_type: Optional[str] = Field(None, max_length=50)
    linked_entity_id: Optional[str] = Field(None, max_length=128)
    linked_finding_id: Optional[str] = Field(None, max_length=128)


class CaseNoteUpdateRequest(BaseModel):
    """Payload to update an existing note."""
    text: Optional[str] = Field(None, min_length=1, max_length=10000)
    note_type: Optional[NoteType] = None


class CaseActionCreateRequest(BaseModel):
    """Payload to create a follow-up action task."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=3000)
    priority: ActionPriority = Field(default=ActionPriority.MEDIUM)
    assigned_to: Optional[str] = Field(None, max_length=100)
    linked_entity_type: Optional[str] = Field(None, max_length=50)
    linked_entity_id: Optional[str] = Field(None, max_length=128)


class CaseActionUpdateRequest(BaseModel):
    """Payload to update an action task."""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=3000)
    status: Optional[ActionStatus] = None
    priority: Optional[ActionPriority] = None
    assigned_to: Optional[str] = Field(None, max_length=100)


# =============================================================================
# Response Schemas
# =============================================================================

class CaseEntityReferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    entity_type: str
    entity_id: str
    reference_role: str
    investigator_note: Optional[str] = None
    added_by: str
    added_at: datetime
    # Enriched cross-case info (if available)
    cross_case_count: Optional[int] = None
    priority_band: Optional[str] = None
    priority_score: Optional[float] = None


class CaseFindingReferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    finding_type: str
    source_id: str
    entity_type: str
    entity_id: str
    investigative_priority: Optional[float] = None
    confidence_band: Optional[str] = None
    methodology_version: str
    source_run_id: Optional[uuid.UUID] = None
    finding_summary: str
    evidence_references: Optional[Dict[str, Any]] = None
    added_by: str
    added_at: datetime


class CaseEvidenceReferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    evidence_class: str
    evidence_source: str
    source_record_id: str
    evidence_timestamp: Optional[datetime] = None
    description: str
    provenance_ids: Optional[List[int]] = None
    added_by: str
    added_at: datetime


class CaseNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    author: str
    note_type: str
    text: str
    linked_entity_type: Optional[str] = None
    linked_entity_id: Optional[str] = None
    linked_finding_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CaseActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_id: uuid.UUID
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    assigned_to: Optional[str] = None
    linked_entity_type: Optional[str] = None
    linked_entity_id: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class CaseActivityEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: uuid.UUID
    event_type: str
    actor: str
    summary: str
    event_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime


class CaseSummaryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_number: str
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    tags: List[str]
    created_by: str
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime] = None
    methodology_version: str
    entity_count: int = 0
    finding_count: int = 0
    evidence_count: int = 0
    note_count: int = 0
    open_action_count: int = 0


class CasesListResponse(BaseModel):
    total_count: int
    limit: int
    offset: int
    items: List[CaseSummaryItem]


class CaseDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    case_number: str
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    tags: List[str]
    created_by: str
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime] = None
    methodology_version: str
    entities: List[CaseEntityReferenceResponse] = Field(default_factory=list)
    findings: List[CaseFindingReferenceResponse] = Field(default_factory=list)
    evidence_refs: List[CaseEvidenceReferenceResponse] = Field(default_factory=list)
    notes: List[CaseNoteResponse] = Field(default_factory=list)
    actions: List[CaseActionResponse] = Field(default_factory=list)
    recent_activity: List[CaseActivityEventResponse] = Field(default_factory=list)


# =============================================================================
# Cross-Case Intelligence Schemas
# =============================================================================

class CrossCaseRecurringEntityItem(BaseModel):
    entity_type: str
    entity_id: str
    case_count: int
    cases: List[Dict[str, Any]]
    disclaimer: str = (
        "Cross-case recurrence indicates investigative co-occurrence across multiple case dossiers. "
        "It does NOT imply criminal organization, legal ownership, or guilt."
    )


class CrossCaseRecurringResponse(BaseModel):
    total_count: int
    items: List[CrossCaseRecurringEntityItem]


class CrossCaseEntityLookupResponse(BaseModel):
    entity_type: str
    entity_id: str
    case_count: int
    cases: List[Dict[str, Any]]
    disclaimer: str = (
        "Cross-case recurrence indicates investigative co-occurrence across multiple case dossiers. "
        "It does NOT imply criminal organization, legal ownership, or guilt."
    )
