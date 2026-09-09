"""FastAPI router for Phase 11 Investigation Workspace + Case Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.cases.schemas import (
    CaseActionCreateRequest,
    CaseActionResponse,
    CaseActionUpdateRequest,
    CaseActivityEventResponse,
    CaseDetailResponse,
    CaseEntityReferenceCreateRequest,
    CaseEntityReferenceResponse,
    CaseEvidenceReferenceCreateRequest,
    CaseEvidenceReferenceResponse,
    CaseFindingReferenceCreateRequest,
    CaseFindingReferenceResponse,
    CaseNoteCreateRequest,
    CaseNoteResponse,
    CaseNoteUpdateRequest,
    CasesListResponse,
    CaseSummaryItem,
    CreateCaseRequest,
    CrossCaseEntityLookupResponse,
    CrossCaseRecurringResponse,
    UpdateCaseRequest,
)
from app.cases.service import CaseService
from app.db.session import get_db

router = APIRouter(prefix="/cases", tags=["Investigation Cases"])


# =============================================================================
# Cross-Case Intelligence (Must be declared before /{case_id} to avoid path conflict)
# =============================================================================

@router.get(
    "/cross-case/recurring",
    response_model=CrossCaseRecurringResponse,
    summary="List entities appearing in multiple investigations",
    description=(
        "Identify recurring entities referenced across two or more cases. "
        "Forensic Disclaimer: Recurrence indicates investigative co-occurrence, "
        "NEVER criminal organization, ownership, or guilt."
    ),
)
def get_recurring_entities(
    min_cases: int = Query(2, ge=2, le=20, description="Minimum distinct cases referencing the entity"),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> CrossCaseRecurringResponse:
    service = CaseService(db)
    return service.get_recurring_entities(min_cases=min_cases, limit=limit)


@router.get(
    "/cross-case/entities/{entity_type}/{entity_id}",
    response_model=CrossCaseEntityLookupResponse,
    summary="Lookup all cases referencing an entity",
    description="Retrieve all case dossiers that reference a given entity.",
)
def lookup_entity_cases(
    entity_type: str = Path(..., description="Entity type: IP, TRANSACTION, ADDRESS"),
    entity_id: str = Path(..., description="Canonical entity identifier"),
    db: Session = Depends(get_db),
) -> CrossCaseEntityLookupResponse:
    service = CaseService(db)
    return service.lookup_entity_cases(entity_type, entity_id)


# =============================================================================
# Case Dossier Operations
# =============================================================================

@router.get(
    "",
    response_model=CasesListResponse,
    summary="List investigation cases",
    description="Retrieve paginated cases with filters for status, workflow priority, and search.",
)
def list_cases(
    status: Optional[str] = Query(None, description="Filter by case status: OPEN, ON_HOLD, CLOSED, ARCHIVED"),
    priority: Optional[str] = Query(None, description="Filter by workflow urgency: CRITICAL, HIGH, MEDIUM, LOW"),
    search: Optional[str] = Query(None, min_length=1, max_length=100, description="Search case number, title, description"),
    tag: Optional[str] = Query(None, description="Filter by tag"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> CasesListResponse:
    service = CaseService(db)
    return service.list_cases(
        status_filter=status,
        priority_filter=priority,
        search=search,
        tag=tag,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=CaseSummaryItem,
    status_code=status.HTTP_201_CREATED,
    summary="Open a new investigation case",
    description="Create an investigation dossier. Automatically generates a sequential case number and logs an audit event.",
)
def create_case(
    payload: CreateCaseRequest,
    db: Session = Depends(get_db),
) -> CaseSummaryItem:
    service = CaseService(db)
    return service.create_case(payload)


@router.get(
    "/{case_id}",
    response_model=CaseDetailResponse,
    summary="Get case dossier",
    description="Retrieve complete case information including linked entities, findings, evidence, notes, and tasks.",
)
def get_case(
    case_id: uuid.UUID = Path(..., description="Case UUID"),
    db: Session = Depends(get_db),
) -> CaseDetailResponse:
    service = CaseService(db)
    return service.get_case_detail(case_id)


@router.patch(
    "/{case_id}",
    response_model=CaseDetailResponse,
    summary="Update case metadata or status",
    description="Update case title, description, status, or workflow priority. Changes are logged to the case timeline.",
)
def update_case(
    payload: UpdateCaseRequest,
    case_id: uuid.UUID = Path(..., description="Case UUID"),
    db: Session = Depends(get_db),
) -> CaseDetailResponse:
    service = CaseService(db)
    return service.update_case(case_id, payload)


@router.delete(
    "/{case_id}",
    summary="Delete case workspace",
    description=(
        "Permanently delete case records and notes. "
        "Forensic Invariant: Cascades are strictly confined to case tables. "
        "Authoritative evidence records (blocks, txs, observations) are NEVER touched."
    ),
)
def delete_case(
    case_id: uuid.UUID = Path(..., description="Case UUID"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    service = CaseService(db)
    return service.delete_case(case_id)


# =============================================================================
# Case Entity References
# =============================================================================

@router.get(
    "/{case_id}/entities",
    response_model=List[CaseEntityReferenceResponse],
    summary="List entities linked to case",
)
def list_case_entities(
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> List[CaseEntityReferenceResponse]:
    service = CaseService(db)
    return service.list_entities(case_id)


@router.post(
    "/{case_id}/entities",
    response_model=CaseEntityReferenceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Link an entity to case",
    description="Attach an IP, Transaction, or Bitcoin address to the case with an assigned investigative role.",
)
def link_entity_to_case(
    payload: CaseEntityReferenceCreateRequest,
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseEntityReferenceResponse:
    service = CaseService(db)
    return service.link_entity(case_id, payload)


@router.delete(
    "/{case_id}/entities/{reference_id}",
    summary="Unlink entity from case",
)
def unlink_entity_from_case(
    case_id: uuid.UUID = Path(...),
    reference_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    service = CaseService(db)
    return service.unlink_entity(case_id, reference_id)


# =============================================================================
# Case Finding References
# =============================================================================

@router.get(
    "/{case_id}/findings",
    response_model=List[CaseFindingReferenceResponse],
    summary="List analytical findings attached to case",
)
def list_case_findings(
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> List[CaseFindingReferenceResponse]:
    service = CaseService(db)
    return service.list_findings(case_id)


@router.post(
    "/{case_id}/findings",
    response_model=CaseFindingReferenceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Attach an analytical finding snapshot to case",
    description="Freezes and stores the analytical context (priority score, methodology version) at attachment time.",
)
def attach_finding_to_case(
    payload: CaseFindingReferenceCreateRequest,
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseFindingReferenceResponse:
    service = CaseService(db)
    return service.attach_finding(case_id, payload)


@router.delete(
    "/{case_id}/findings/{reference_id}",
    summary="Remove finding reference from case",
)
def remove_finding_from_case(
    case_id: uuid.UUID = Path(...),
    reference_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    service = CaseService(db)
    return service.remove_finding(case_id, reference_id)


# =============================================================================
# Case Evidence References
# =============================================================================

@router.get(
    "/{case_id}/evidence",
    response_model=List[CaseEvidenceReferenceResponse],
    summary="List evidence references in case",
)
def list_case_evidence(
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> List[CaseEvidenceReferenceResponse]:
    service = CaseService(db)
    return service.list_evidence(case_id)


@router.post(
    "/{case_id}/evidence",
    response_model=CaseEvidenceReferenceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Reference evidence in case",
)
def add_evidence_to_case(
    payload: CaseEvidenceReferenceCreateRequest,
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseEvidenceReferenceResponse:
    service = CaseService(db)
    return service.add_evidence(case_id, payload)


@router.delete(
    "/{case_id}/evidence/{reference_id}",
    summary="Remove evidence reference from case",
)
def remove_evidence_from_case(
    case_id: uuid.UUID = Path(...),
    reference_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    service = CaseService(db)
    return service.remove_evidence(case_id, reference_id)


# =============================================================================
# Case Notes & Hypotheses
# =============================================================================

@router.get(
    "/{case_id}/notes",
    response_model=List[CaseNoteResponse],
    summary="List investigator notes for case",
)
def list_case_notes(
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> List[CaseNoteResponse]:
    service = CaseService(db)
    return service.list_notes(case_id)


@router.post(
    "/{case_id}/notes",
    response_model=CaseNoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an investigator note or hypothesis",
    description="Records human observations, working hypotheses, or decisions. Hypotheses are explicitly marked and never treated as evidence.",
)
def add_note_to_case(
    payload: CaseNoteCreateRequest,
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseNoteResponse:
    service = CaseService(db)
    return service.add_note(case_id, payload)


@router.patch(
    "/{case_id}/notes/{note_id}",
    response_model=CaseNoteResponse,
    summary="Update note content",
)
def update_case_note(
    payload: CaseNoteUpdateRequest,
    case_id: uuid.UUID = Path(...),
    note_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseNoteResponse:
    service = CaseService(db)
    return service.update_note(case_id, note_id, payload)


@router.delete(
    "/{case_id}/notes/{note_id}",
    summary="Delete note",
)
def delete_case_note(
    case_id: uuid.UUID = Path(...),
    note_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    service = CaseService(db)
    return service.delete_note(case_id, note_id)


# =============================================================================
# Case Actions / Tasks
# =============================================================================

@router.get(
    "/{case_id}/actions",
    response_model=List[CaseActionResponse],
    summary="List follow-up actions for case",
)
def list_case_actions(
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> List[CaseActionResponse]:
    service = CaseService(db)
    return service.list_actions(case_id)


@router.post(
    "/{case_id}/actions",
    response_model=CaseActionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a follow-up action task",
)
def add_action_to_case(
    payload: CaseActionCreateRequest,
    case_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseActionResponse:
    service = CaseService(db)
    return service.add_action(case_id, payload)


@router.patch(
    "/{case_id}/actions/{action_id}",
    response_model=CaseActionResponse,
    summary="Update task status or details",
)
def update_case_action(
    payload: CaseActionUpdateRequest,
    case_id: uuid.UUID = Path(...),
    action_id: uuid.UUID = Path(...),
    db: Session = Depends(get_db),
) -> CaseActionResponse:
    service = CaseService(db)
    return service.update_action(case_id, action_id, payload)


# =============================================================================
# Case Workflow Activity Timeline
# =============================================================================

@router.get(
    "/{case_id}/timeline",
    response_model=List[CaseActivityEventResponse],
    summary="Retrieve chronological case workflow audit timeline",
    description="Immutable audit trail of investigator actions, status transitions, and reference events.",
)
def get_case_timeline(
    case_id: uuid.UUID = Path(...),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> List[CaseActivityEventResponse]:
    service = CaseService(db)
    return service.get_timeline(case_id, limit=limit, offset=offset)
