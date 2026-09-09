"""Business logic and validation service for Phase 11 Investigation Workspace.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from typing import Any, Dict, List, Optional, Tuple
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.cases.repository import CaseRepository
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
    CrossCaseRecurringEntityItem,
    CrossCaseRecurringResponse,
    UpdateCaseRequest,
)
from app.db.models.blockchain import BlockchainAddressModel, BlockchainTransactionModel
from app.db.models.network import NetworkObservationModel
from app.db.models.intelligence import InvestigativePriorityModel


class CaseService:
    """Service managing business rules, validation, and operations for cases."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = CaseRepository(db)

    # =========================================================================
    # Entity Validation
    # =========================================================================

    def validate_entity(self, entity_type: str, entity_id: str) -> None:
        """Validate that an entity type is recognized and identifier is well-formed."""
        clean_type = entity_type.strip().upper()
        clean_id = entity_id.strip()

        if clean_type not in ["IP", "TRANSACTION", "ADDRESS"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid entity_type '{entity_type}'. Must be IP, TRANSACTION, or ADDRESS.",
            )

        if not clean_id or len(clean_id) < 2 or len(clean_id) > 128:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid entity_id format: '{entity_id}'. Must be 2-128 characters.",
            )

    # =========================================================================
    # Case Dossier Operations
    # =========================================================================

    def create_case(self, req: CreateCaseRequest) -> CaseSummaryItem:
        """Open a new investigation case."""
        case = self.repo.create_case(
            title=req.title,
            description=req.description,
            priority=req.priority.value,
            tags=req.tags,
            created_by=req.created_by,
        )
        return CaseSummaryItem(
            id=case.id,
            case_number=case.case_number,
            title=case.title,
            description=case.description,
            status=case.status,
            priority=case.priority,
            tags=case.tags or [],
            created_by=case.created_by,
            created_at=case.created_at,
            updated_at=case.updated_at,
            closed_at=case.closed_at,
            methodology_version=case.methodology_version,
            entity_count=0,
            finding_count=0,
            evidence_count=0,
            note_count=0,
            open_action_count=0,
        )

    def get_case_detail(self, case_id: uuid.UUID) -> CaseDetailResponse:
        """Fetch comprehensive case dossier with all linked references and activity."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )

        # Enriched entities
        entities_data = self.repo.list_case_entities(case_id)
        entity_responses = [CaseEntityReferenceResponse(**e) for e in entities_data]

        # Findings
        findings = [CaseFindingReferenceResponse.model_validate(f) for f in case.findings]

        # Evidence references
        evidence_refs = [CaseEvidenceReferenceResponse.model_validate(e) for e in case.evidence_refs]

        # Notes
        notes = [CaseNoteResponse.model_validate(n) for n in case.notes]

        # Actions
        actions = [CaseActionResponse.model_validate(a) for a in case.actions]

        # Recent timeline
        recent_activity = [
            CaseActivityEventResponse.model_validate(ev)
            for ev in case.activity_events[:20]
        ]

        return CaseDetailResponse(
            id=case.id,
            case_number=case.case_number,
            title=case.title,
            description=case.description,
            status=case.status,
            priority=case.priority,
            tags=case.tags or [],
            created_by=case.created_by,
            created_at=case.created_at,
            updated_at=case.updated_at,
            closed_at=case.closed_at,
            methodology_version=case.methodology_version,
            entities=entity_responses,
            findings=findings,
            evidence_refs=evidence_refs,
            notes=notes,
            actions=actions,
            recent_activity=recent_activity,
        )

    def list_cases(
        self,
        status_filter: Optional[str] = None,
        priority_filter: Optional[str] = None,
        search: Optional[str] = None,
        tag: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> CasesListResponse:
        """List paginated cases."""
        safe_limit = min(max(1, limit), 100)
        items, total_count = self.repo.list_cases(
            status=status_filter,
            priority=priority_filter,
            search=search,
            tag=tag,
            limit=safe_limit,
            offset=max(0, offset),
        )
        summary_items = [CaseSummaryItem(**item) for item in items]
        return CasesListResponse(
            total_count=total_count,
            limit=safe_limit,
            offset=offset,
            items=summary_items,
        )

    def update_case(self, case_id: uuid.UUID, req: UpdateCaseRequest) -> CaseDetailResponse:
        """Update case metadata and return updated dossier."""
        updated = self.repo.update_case(
            case_id=case_id,
            title=req.title,
            description=req.description,
            status=req.status.value if req.status else None,
            priority=req.priority.value if req.priority else None,
            tags=req.tags,
        )
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        return self.get_case_detail(case_id)

    def delete_case(self, case_id: uuid.UUID) -> Dict[str, Any]:
        """Delete case workspace records. Leaves all authoritative evidence records untouched."""
        success = self.repo.delete_case(case_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        return {"deleted": True, "case_id": str(case_id)}

    # =========================================================================
    # Entity References
    # =========================================================================

    def link_entity(
        self, case_id: uuid.UUID, req: CaseEntityReferenceCreateRequest
    ) -> CaseEntityReferenceResponse:
        """Link an entity to a case."""
        self.validate_entity(req.entity_type, req.entity_id)

        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )

        ref = self.repo.add_entity_reference(
            case_id=case_id,
            entity_type=req.entity_type,
            entity_id=req.entity_id,
            reference_role=req.reference_role.value,
            investigator_note=req.investigator_note,
            added_by=req.added_by,
        )
        return CaseEntityReferenceResponse.model_validate(ref)

    def list_entities(self, case_id: uuid.UUID) -> List[CaseEntityReferenceResponse]:
        """List entities linked to a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        data = self.repo.list_case_entities(case_id)
        return [CaseEntityReferenceResponse(**d) for d in data]

    def unlink_entity(self, case_id: uuid.UUID, reference_id: uuid.UUID) -> Dict[str, Any]:
        """Remove entity reference from case."""
        success = self.repo.remove_entity_reference(case_id, reference_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity reference '{reference_id}' not found in case '{case_id}'.",
            )
        return {"unlinked": True, "reference_id": str(reference_id)}

    # =========================================================================
    # Finding References
    # =========================================================================

    def attach_finding(
        self, case_id: uuid.UUID, req: CaseFindingReferenceCreateRequest
    ) -> CaseFindingReferenceResponse:
        """Attach a Phase 9 analytical finding snapshot to a case."""
        self.validate_entity(req.entity_type, req.entity_id)

        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )

        ref = self.repo.add_finding_reference(
            case_id=case_id,
            finding_type=req.finding_type,
            source_id=req.source_id,
            entity_type=req.entity_type,
            entity_id=req.entity_id,
            finding_summary=req.finding_summary,
            investigative_priority=req.investigative_priority,
            confidence_band=req.confidence_band,
            methodology_version=req.methodology_version,
            source_run_id=req.source_run_id,
            evidence_references=req.evidence_references,
            added_by=req.added_by,
        )
        return CaseFindingReferenceResponse.model_validate(ref)

    def list_findings(self, case_id: uuid.UUID) -> List[CaseFindingReferenceResponse]:
        """List findings attached to a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        findings = self.repo.list_case_findings(case_id)
        return [CaseFindingReferenceResponse.model_validate(f) for f in findings]

    def remove_finding(self, case_id: uuid.UUID, reference_id: uuid.UUID) -> Dict[str, Any]:
        """Remove a finding reference from a case."""
        success = self.repo.remove_finding_reference(case_id, reference_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Finding reference '{reference_id}' not found in case '{case_id}'.",
            )
        return {"removed": True, "reference_id": str(reference_id)}

    # =========================================================================
    # Evidence References
    # =========================================================================

    def add_evidence(
        self, case_id: uuid.UUID, req: CaseEvidenceReferenceCreateRequest
    ) -> CaseEvidenceReferenceResponse:
        """Reference an evidence record in a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )

        ref = self.repo.add_evidence_reference(
            case_id=case_id,
            evidence_class=req.evidence_class,
            evidence_source=req.evidence_source,
            source_record_id=req.source_record_id,
            description=req.description,
            evidence_timestamp=req.evidence_timestamp,
            provenance_ids=req.provenance_ids,
            added_by=req.added_by,
        )
        return CaseEvidenceReferenceResponse.model_validate(ref)

    def list_evidence(self, case_id: uuid.UUID) -> List[CaseEvidenceReferenceResponse]:
        """List evidence references in a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        refs = self.repo.list_case_evidence(case_id)
        return [CaseEvidenceReferenceResponse.model_validate(r) for r in refs]

    def remove_evidence(self, case_id: uuid.UUID, reference_id: uuid.UUID) -> Dict[str, Any]:
        """Remove evidence reference from a case."""
        success = self.repo.remove_evidence_reference(case_id, reference_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Evidence reference '{reference_id}' not found in case '{case_id}'.",
            )
        return {"removed": True, "reference_id": str(reference_id)}

    # =========================================================================
    # Notes & Hypotheses
    # =========================================================================

    def add_note(self, case_id: uuid.UUID, req: CaseNoteCreateRequest) -> CaseNoteResponse:
        """Add an investigator note or hypothesis to a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )

        note = self.repo.add_note(
            case_id=case_id,
            text=req.text,
            note_type=req.note_type.value,
            author=req.author,
            linked_entity_type=req.linked_entity_type,
            linked_entity_id=req.linked_entity_id,
            linked_finding_id=req.linked_finding_id,
        )
        return CaseNoteResponse.model_validate(note)

    def list_notes(self, case_id: uuid.UUID) -> List[CaseNoteResponse]:
        """List notes attached to a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        notes = self.repo.list_notes(case_id)
        return [CaseNoteResponse.model_validate(n) for n in notes]

    def update_note(
        self, case_id: uuid.UUID, note_id: uuid.UUID, req: CaseNoteUpdateRequest
    ) -> CaseNoteResponse:
        """Update an existing note."""
        note = self.repo.update_note(
            case_id=case_id,
            note_id=note_id,
            text=req.text,
            note_type=req.note_type.value if req.note_type else None,
        )
        if not note:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Note '{note_id}' not found in case '{case_id}'.",
            )
        return CaseNoteResponse.model_validate(note)

    def delete_note(self, case_id: uuid.UUID, note_id: uuid.UUID) -> Dict[str, Any]:
        """Delete note."""
        success = self.repo.delete_note(case_id, note_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Note '{note_id}' not found in case '{case_id}'.",
            )
        return {"deleted": True, "note_id": str(note_id)}

    # =========================================================================
    # Actions / Tasks
    # =========================================================================

    def add_action(self, case_id: uuid.UUID, req: CaseActionCreateRequest) -> CaseActionResponse:
        """Create a follow-up action task."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )

        action = self.repo.add_action(
            case_id=case_id,
            title=req.title,
            description=req.description,
            priority=req.priority.value,
            assigned_to=req.assigned_to,
            linked_entity_type=req.linked_entity_type,
            linked_entity_id=req.linked_entity_id,
        )
        return CaseActionResponse.model_validate(action)

    def list_actions(self, case_id: uuid.UUID) -> List[CaseActionResponse]:
        """List tasks for a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        actions = self.repo.list_actions(case_id)
        return [CaseActionResponse.model_validate(a) for a in actions]

    def update_action(
        self, case_id: uuid.UUID, action_id: uuid.UUID, req: CaseActionUpdateRequest
    ) -> CaseActionResponse:
        """Update an action task."""
        action = self.repo.update_action(
            case_id=case_id,
            action_id=action_id,
            title=req.title,
            description=req.description,
            status=req.status.value if req.status else None,
            priority=req.priority.value if req.priority else None,
            assigned_to=req.assigned_to,
        )
        if not action:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Action '{action_id}' not found in case '{case_id}'.",
            )
        return CaseActionResponse.model_validate(action)

    # =========================================================================
    # Timeline
    # =========================================================================

    def get_timeline(
        self, case_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> List[CaseActivityEventResponse]:
        """Retrieve chronological activity events for a case."""
        case = self.repo.get_case(case_id)
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Case '{case_id}' not found.",
            )
        safe_limit = min(max(1, limit), 100)
        events = self.repo.list_timeline(case_id, limit=safe_limit, offset=max(0, offset))
        return [CaseActivityEventResponse.model_validate(e) for e in events]

    # =========================================================================
    # Cross-Case Intelligence
    # =========================================================================

    def get_recurring_entities(
        self, min_cases: int = 2, limit: int = 50
    ) -> CrossCaseRecurringResponse:
        """Discover entities appearing in multiple investigations."""
        safe_limit = min(max(1, limit), 100)
        items = self.repo.get_recurring_entities(min_cases=min_cases, limit=safe_limit)
        response_items = [CrossCaseRecurringEntityItem(**it) for it in items]
        return CrossCaseRecurringResponse(
            total_count=len(response_items),
            items=response_items,
        )

    def lookup_entity_cases(
        self, entity_type: str, entity_id: str
    ) -> CrossCaseEntityLookupResponse:
        """Lookup all cases referencing an entity."""
        self.validate_entity(entity_type, entity_id)
        cases = self.repo.get_cases_for_entity(entity_type, entity_id)
        return CrossCaseEntityLookupResponse(
            entity_type=entity_type.strip().upper(),
            entity_id=entity_id.strip(),
            case_count=len(cases),
            cases=cases,
        )
