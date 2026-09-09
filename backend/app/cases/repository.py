"""Data persistence and query repository for Phase 11 Investigation Workspace.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db.models.cases import (
    CaseActionModel,
    CaseActivityEventModel,
    CaseEntityReferenceModel,
    CaseEvidenceReferenceModel,
    CaseFindingReferenceModel,
    CaseNoteModel,
    InvestigationCaseModel,
)
from app.db.models.intelligence import InvestigativePriorityModel


class CaseRepository:
    """Repository managing Phase 11 case dossiers, references, notes, and activity timeline."""

    def __init__(self, db: Session):
        self.db = db

    # =========================================================================
    # Case Lifecycle
    # =========================================================================

    def generate_next_case_number(self) -> str:
        """Deterministically generate sequential case number e.g. CASE-2026-0001."""
        year = datetime.now(timezone.utc).year
        prefix = f"CASE-{year}-"
        
        stmt = (
            select(InvestigationCaseModel.case_number)
            .where(InvestigationCaseModel.case_number.like(f"{prefix}%"))
            .order_by(desc(InvestigationCaseModel.case_number))
            .limit(1)
        )
        last_num_str = self.db.execute(stmt).scalar_one_or_none()
        
        if last_num_str:
            try:
                seq = int(last_num_str.split("-")[-1]) + 1
            except ValueError:
                seq = 1
        else:
            seq = 1
            
        return f"{prefix}{seq:04d}"

    def create_case(
        self,
        title: str,
        description: Optional[str] = None,
        priority: str = "MEDIUM",
        tags: Optional[List[str]] = None,
        created_by: str = "investigator",
    ) -> InvestigationCaseModel:
        """Create a new investigation case and log the initial creation audit event."""
        case_number = self.generate_next_case_number()
        case = InvestigationCaseModel(
            id=uuid.uuid4(),
            case_number=case_number,
            title=title.strip(),
            description=description.strip() if description else None,
            status="OPEN",
            priority=priority,
            tags=tags or [],
            created_by=created_by.strip(),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            methodology_version="1.0.0",
        )
        self.db.add(case)
        self.db.flush()

        # Append initial activity event
        self.log_activity(
            case_id=case.id,
            event_type="CASE_CREATED",
            actor=created_by,
            summary=f"Case {case_number} opened: '{title}' with {priority} workflow priority.",
            metadata={"title": title, "priority": priority, "case_number": case_number},
        )
        self.db.commit()
        self.db.refresh(case)
        return case

    def get_case(self, case_id: uuid.UUID) -> Optional[InvestigationCaseModel]:
        """Fetch full case dossier with relationships."""
        stmt = (
            select(InvestigationCaseModel)
            .options(
                joinedload(InvestigationCaseModel.entities),
                joinedload(InvestigationCaseModel.findings),
                joinedload(InvestigationCaseModel.evidence_refs),
                joinedload(InvestigationCaseModel.notes),
                joinedload(InvestigationCaseModel.actions),
            )
            .where(InvestigationCaseModel.id == case_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_case_by_number(self, case_number: str) -> Optional[InvestigationCaseModel]:
        """Fetch case by human-readable reference number."""
        stmt = select(InvestigationCaseModel).where(
            InvestigationCaseModel.case_number == case_number.strip()
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_cases(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        search: Optional[str] = None,
        tag: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List cases with counts and filtering."""
        query = select(InvestigationCaseModel)
        conditions = []

        if status:
            conditions.append(InvestigationCaseModel.status == status.strip().upper())
        if priority:
            conditions.append(InvestigationCaseModel.priority == priority.strip().upper())
        if search:
            s_term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    InvestigationCaseModel.title.ilike(s_term),
                    InvestigationCaseModel.case_number.ilike(s_term),
                    InvestigationCaseModel.description.ilike(s_term),
                )
            )

        if conditions:
            query = query.where(and_(*conditions))

        # Total count
        count_stmt = select(func.count()).select_from(query.subquery())
        total_count = self.db.execute(count_stmt).scalar() or 0

        # Paginated query
        stmt = (
            query.order_by(desc(InvestigationCaseModel.updated_at))
            .limit(limit)
            .offset(offset)
        )
        cases = self.db.execute(stmt).scalars().all()

        results = []
        for c in cases:
            # Query reference counts
            entity_count = self.db.execute(
                select(func.count()).where(CaseEntityReferenceModel.case_id == c.id)
            ).scalar() or 0
            finding_count = self.db.execute(
                select(func.count()).where(CaseFindingReferenceModel.case_id == c.id)
            ).scalar() or 0
            evidence_count = self.db.execute(
                select(func.count()).where(CaseEvidenceReferenceModel.case_id == c.id)
            ).scalar() or 0
            note_count = self.db.execute(
                select(func.count()).where(CaseNoteModel.case_id == c.id)
            ).scalar() or 0
            open_action_count = self.db.execute(
                select(func.count()).where(
                    and_(
                        CaseActionModel.case_id == c.id,
                        CaseActionModel.status.in_(["TODO", "IN_PROGRESS"]),
                    )
                )
            ).scalar() or 0

            results.append({
                "id": c.id,
                "case_number": c.case_number,
                "title": c.title,
                "description": c.description,
                "status": c.status,
                "priority": c.priority,
                "tags": c.tags or [],
                "created_by": c.created_by,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
                "closed_at": c.closed_at,
                "methodology_version": c.methodology_version,
                "entity_count": entity_count,
                "finding_count": finding_count,
                "evidence_count": evidence_count,
                "note_count": note_count,
                "open_action_count": open_action_count,
            })

        return results, total_count

    def update_case(
        self,
        case_id: uuid.UUID,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        tags: Optional[List[str]] = None,
        actor: str = "investigator",
    ) -> Optional[InvestigationCaseModel]:
        """Update case fields and log audit activity."""
        case = self.db.execute(
            select(InvestigationCaseModel).where(InvestigationCaseModel.id == case_id)
        ).scalar_one_or_none()
        if not case:
            return None

        changes = []
        if title is not None and title.strip() != case.title:
            changes.append(f"Title changed to '{title.strip()}'")
            case.title = title.strip()
        if description is not None and description.strip() != case.description:
            case.description = description.strip()
        if status is not None and status.strip().upper() != case.status:
            old_status = case.status
            new_status = status.strip().upper()
            changes.append(f"Status changed from {old_status} to {new_status}")
            case.status = new_status
            if new_status in ["CLOSED", "ARCHIVED"] and not case.closed_at:
                case.closed_at = datetime.now(timezone.utc)
            elif new_status == "OPEN":
                case.closed_at = None
        if priority is not None and priority.strip().upper() != case.priority:
            old_p = case.priority
            new_p = priority.strip().upper()
            changes.append(f"Priority changed from {old_p} to {new_p}")
            case.priority = new_p
        if tags is not None:
            case.tags = tags

        case.updated_at = datetime.now(timezone.utc)

        if changes:
            self.log_activity(
                case_id=case.id,
                event_type="STATUS_CHANGED" if status else "CASE_UPDATED",
                actor=actor,
                summary="; ".join(changes),
                metadata={"changes": changes},
            )

        self.db.commit()
        self.db.refresh(case)
        return case

    def delete_case(self, case_id: uuid.UUID) -> bool:
        """Delete case workspace records. Foreign keys cascade strictly within case tables."""
        case = self.db.execute(
            select(InvestigationCaseModel).where(InvestigationCaseModel.id == case_id)
        ).scalar_one_or_none()
        if not case:
            return False

        self.db.delete(case)
        self.db.commit()
        return True

    # =========================================================================
    # Entity References & Cross-Case Recurrence
    # =========================================================================

    def add_entity_reference(
        self,
        case_id: uuid.UUID,
        entity_type: str,
        entity_id: str,
        reference_role: str = "SUPPORTING",
        investigator_note: Optional[str] = None,
        added_by: str = "investigator",
    ) -> CaseEntityReferenceModel:
        """Link an entity to a case without modifying source evidence."""
        e_type = entity_type.strip().upper()
        e_id = entity_id.strip()

        # Check existing link
        stmt = select(CaseEntityReferenceModel).where(
            and_(
                CaseEntityReferenceModel.case_id == case_id,
                CaseEntityReferenceModel.entity_type == e_type,
                CaseEntityReferenceModel.entity_id == e_id,
            )
        )
        existing = self.db.execute(stmt).scalar_one_or_none()
        if existing:
            # Update role/note if changed
            existing.reference_role = reference_role
            if investigator_note:
                existing.investigator_note = investigator_note
            self.db.commit()
            return existing

        ref = CaseEntityReferenceModel(
            id=uuid.uuid4(),
            case_id=case_id,
            entity_type=e_type,
            entity_id=e_id,
            reference_role=reference_role,
            investigator_note=investigator_note,
            added_by=added_by,
            added_at=datetime.now(timezone.utc),
        )
        self.db.add(ref)
        self.db.flush()

        self.log_activity(
            case_id=case_id,
            event_type="ENTITY_LINKED",
            actor=added_by,
            summary=f"Linked {e_type} '{e_id}' as {reference_role}.",
            metadata={"entity_type": e_type, "entity_id": e_id, "role": reference_role},
        )
        self.db.commit()
        self.db.refresh(ref)
        return ref

    def list_case_entities(self, case_id: uuid.UUID) -> List[Dict[str, Any]]:
        """List entities linked to a case enriched with priority and cross-case counts."""
        stmt = (
            select(CaseEntityReferenceModel)
            .where(CaseEntityReferenceModel.case_id == case_id)
            .order_by(desc(CaseEntityReferenceModel.added_at))
        )
        refs = self.db.execute(stmt).scalars().all()
        results = []

        for r in refs:
            # Cross-case count
            count_stmt = select(func.count(func.distinct(CaseEntityReferenceModel.case_id))).where(
                and_(
                    CaseEntityReferenceModel.entity_type == r.entity_type,
                    CaseEntityReferenceModel.entity_id == r.entity_id,
                )
            )
            cross_count = self.db.execute(count_stmt).scalar() or 1

            # Priority evaluation snapshot if available
            p_stmt = select(InvestigativePriorityModel).where(
                InvestigativePriorityModel.entity_id == r.entity_id
            ).limit(1)
            p_rec = self.db.execute(p_stmt).scalar_one_or_none()

            results.append({
                "id": r.id,
                "case_id": r.case_id,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "reference_role": r.reference_role,
                "investigator_note": r.investigator_note,
                "added_by": r.added_by,
                "added_at": r.added_at,
                "cross_case_count": cross_count,
                "priority_band": p_rec.priority_band if p_rec else None,
                "priority_score": float(p_rec.priority_score) if p_rec else None,
            })

        return results

    def remove_entity_reference(
        self, case_id: uuid.UUID, reference_id: uuid.UUID, actor: str = "investigator"
    ) -> bool:
        """Remove an entity reference from a case."""
        stmt = select(CaseEntityReferenceModel).where(
            and_(
                CaseEntityReferenceModel.id == reference_id,
                CaseEntityReferenceModel.case_id == case_id,
            )
        )
        ref = self.db.execute(stmt).scalar_one_or_none()
        if not ref:
            return False

        e_type, e_id = ref.entity_type, ref.entity_id
        self.db.delete(ref)
        self.log_activity(
            case_id=case_id,
            event_type="ENTITY_UNLINKED",
            actor=actor,
            summary=f"Unlinked {e_type} '{e_id}' from case.",
            metadata={"entity_type": e_type, "entity_id": e_id},
        )
        self.db.commit()
        return True

    def get_recurring_entities(self, min_cases: int = 2, limit: int = 50) -> List[Dict[str, Any]]:
        """Identify entities referenced in multiple cases for institutional intelligence."""
        stmt = (
            select(
                CaseEntityReferenceModel.entity_type,
                CaseEntityReferenceModel.entity_id,
                func.count(func.distinct(CaseEntityReferenceModel.case_id)).label("case_count"),
            )
            .group_by(
                CaseEntityReferenceModel.entity_type,
                CaseEntityReferenceModel.entity_id,
            )
            .having(func.count(func.distinct(CaseEntityReferenceModel.case_id)) >= min_cases)
            .order_by(desc("case_count"))
            .limit(limit)
        )
        rows = self.db.execute(stmt).all()
        results = []

        for row in rows:
            e_type, e_id, count = row[0], row[1], row[2]
            # Fetch cases referencing this entity
            cases_stmt = (
                select(InvestigationCaseModel.id, InvestigationCaseModel.case_number, InvestigationCaseModel.title)
                .join(CaseEntityReferenceModel, CaseEntityReferenceModel.case_id == InvestigationCaseModel.id)
                .where(
                    and_(
                        CaseEntityReferenceModel.entity_type == e_type,
                        CaseEntityReferenceModel.entity_id == e_id,
                    )
                )
            )
            case_items = [
                {"id": c[0], "case_number": c[1], "title": c[2]}
                for c in self.db.execute(cases_stmt).all()
            ]
            results.append({
                "entity_type": e_type,
                "entity_id": e_id,
                "case_count": count,
                "cases": case_items,
            })

        return results

    def get_cases_for_entity(self, entity_type: str, entity_id: str) -> List[Dict[str, Any]]:
        """Fetch all cases referencing a specific entity."""
        e_type = entity_type.strip().upper()
        e_id = entity_id.strip()

        stmt = (
            select(
                InvestigationCaseModel.id,
                InvestigationCaseModel.case_number,
                InvestigationCaseModel.title,
                InvestigationCaseModel.status,
                InvestigationCaseModel.priority,
                CaseEntityReferenceModel.reference_role,
                CaseEntityReferenceModel.added_at,
            )
            .join(CaseEntityReferenceModel, CaseEntityReferenceModel.case_id == InvestigationCaseModel.id)
            .where(
                and_(
                    CaseEntityReferenceModel.entity_type == e_type,
                    CaseEntityReferenceModel.entity_id == e_id,
                )
            )
            .order_by(desc(InvestigationCaseModel.updated_at))
        )
        cases = []
        for r in self.db.execute(stmt).all():
            cases.append({
                "id": r[0],
                "case_number": r[1],
                "title": r[2],
                "status": r[3],
                "priority": r[4],
                "reference_role": r[5],
                "added_at": r[6],
            })
        return cases

    # =========================================================================
    # Finding References
    # =========================================================================

    def add_finding_reference(
        self,
        case_id: uuid.UUID,
        finding_type: str,
        source_id: str,
        entity_type: str,
        entity_id: str,
        finding_summary: str,
        investigative_priority: Optional[float] = None,
        confidence_band: Optional[str] = None,
        methodology_version: str = "1.0.0",
        source_run_id: Optional[uuid.UUID] = None,
        evidence_references: Optional[Dict[str, Any]] = None,
        added_by: str = "investigator",
    ) -> CaseFindingReferenceModel:
        """Attach an analytical finding snapshot to a case."""
        stmt = select(CaseFindingReferenceModel).where(
            and_(
                CaseFindingReferenceModel.case_id == case_id,
                CaseFindingReferenceModel.finding_type == finding_type,
                CaseFindingReferenceModel.source_id == source_id,
            )
        )
        existing = self.db.execute(stmt).scalar_one_or_none()
        if existing:
            return existing

        ref = CaseFindingReferenceModel(
            id=uuid.uuid4(),
            case_id=case_id,
            finding_type=finding_type,
            source_id=source_id,
            entity_type=entity_type.strip().upper(),
            entity_id=entity_id.strip(),
            investigative_priority=investigative_priority,
            confidence_band=confidence_band,
            methodology_version=methodology_version,
            source_run_id=source_run_id,
            finding_summary=finding_summary,
            evidence_references=evidence_references,
            added_by=added_by,
            added_at=datetime.now(timezone.utc),
        )
        self.db.add(ref)
        self.db.flush()

        self.log_activity(
            case_id=case_id,
            event_type="FINDING_ATTACHED",
            actor=added_by,
            summary=f"Attached {finding_type} finding for {entity_type} '{entity_id}'.",
            metadata={"finding_type": finding_type, "source_id": source_id, "score": investigative_priority},
        )
        self.db.commit()
        self.db.refresh(ref)
        return ref

    def list_case_findings(self, case_id: uuid.UUID) -> List[CaseFindingReferenceModel]:
        """List findings attached to a case."""
        stmt = (
            select(CaseFindingReferenceModel)
            .where(CaseFindingReferenceModel.case_id == case_id)
            .order_by(desc(CaseFindingReferenceModel.added_at))
        )
        return list(self.db.execute(stmt).scalars().all())

    def remove_finding_reference(
        self, case_id: uuid.UUID, reference_id: uuid.UUID, actor: str = "investigator"
    ) -> bool:
        """Remove a finding reference from a case."""
        stmt = select(CaseFindingReferenceModel).where(
            and_(
                CaseFindingReferenceModel.id == reference_id,
                CaseFindingReferenceModel.case_id == case_id,
            )
        )
        ref = self.db.execute(stmt).scalar_one_or_none()
        if not ref:
            return False

        f_type = ref.finding_type
        self.db.delete(ref)
        self.log_activity(
            case_id=case_id,
            event_type="FINDING_REMOVED",
            actor=actor,
            summary=f"Removed {f_type} finding reference.",
            metadata={"finding_type": f_type},
        )
        self.db.commit()
        return True

    # =========================================================================
    # Evidence References
    # =========================================================================

    def add_evidence_reference(
        self,
        case_id: uuid.UUID,
        evidence_class: str,
        evidence_source: str,
        source_record_id: str,
        description: str,
        evidence_timestamp: Optional[datetime] = None,
        provenance_ids: Optional[List[int]] = None,
        added_by: str = "investigator",
    ) -> CaseEvidenceReferenceModel:
        """Link an evidence reference to a case."""
        ref = CaseEvidenceReferenceModel(
            id=uuid.uuid4(),
            case_id=case_id,
            evidence_class=evidence_class.strip().upper(),
            evidence_source=evidence_source.strip().upper(),
            source_record_id=source_record_id.strip(),
            evidence_timestamp=evidence_timestamp,
            description=description.strip(),
            provenance_ids=provenance_ids or [],
            added_by=added_by,
            added_at=datetime.now(timezone.utc),
        )
        self.db.add(ref)
        self.db.flush()

        self.log_activity(
            case_id=case_id,
            event_type="EVIDENCE_REFERENCED",
            actor=added_by,
            summary=f"Referenced {evidence_class} evidence from {evidence_source}: '{description[:60]}...'",
            metadata={"evidence_class": evidence_class, "source": evidence_source},
        )
        self.db.commit()
        self.db.refresh(ref)
        return ref

    def list_case_evidence(self, case_id: uuid.UUID) -> List[CaseEvidenceReferenceModel]:
        """List evidence references attached to a case."""
        stmt = (
            select(CaseEvidenceReferenceModel)
            .where(CaseEvidenceReferenceModel.case_id == case_id)
            .order_by(desc(CaseEvidenceReferenceModel.added_at))
        )
        return list(self.db.execute(stmt).scalars().all())

    def remove_evidence_reference(
        self, case_id: uuid.UUID, reference_id: uuid.UUID, actor: str = "investigator"
    ) -> bool:
        """Remove an evidence reference from a case."""
        stmt = select(CaseEvidenceReferenceModel).where(
            and_(
                CaseEvidenceReferenceModel.id == reference_id,
                CaseEvidenceReferenceModel.case_id == case_id,
            )
        )
        ref = self.db.execute(stmt).scalar_one_or_none()
        if not ref:
            return False

        self.db.delete(ref)
        self.log_activity(
            case_id=case_id,
            event_type="EVIDENCE_REMOVED",
            actor=actor,
            summary="Removed evidence reference.",
            metadata={"reference_id": str(reference_id)},
        )
        self.db.commit()
        return True

    # =========================================================================
    # Notes & Hypotheses
    # =========================================================================

    def add_note(
        self,
        case_id: uuid.UUID,
        text: str,
        note_type: str = "OBSERVATION",
        author: str = "investigator",
        linked_entity_type: Optional[str] = None,
        linked_entity_id: Optional[str] = None,
        linked_finding_id: Optional[str] = None,
    ) -> CaseNoteModel:
        """Record an investigator-authored note or working hypothesis."""
        note = CaseNoteModel(
            id=uuid.uuid4(),
            case_id=case_id,
            author=author.strip(),
            note_type=note_type.strip().upper(),
            text=text.strip(),
            linked_entity_type=linked_entity_type,
            linked_entity_id=linked_entity_id,
            linked_finding_id=linked_finding_id,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.db.add(note)
        self.db.flush()

        self.log_activity(
            case_id=case_id,
            event_type="NOTE_ADDED",
            actor=author,
            summary=f"Added {note_type} note: '{text[:60]}...'",
            metadata={"note_type": note_type, "note_id": str(note.id)},
        )
        self.db.commit()
        self.db.refresh(note)
        return note

    def list_notes(self, case_id: uuid.UUID) -> List[CaseNoteModel]:
        """List notes attached to a case."""
        stmt = (
            select(CaseNoteModel)
            .where(CaseNoteModel.case_id == case_id)
            .order_by(desc(CaseNoteModel.created_at))
        )
        return list(self.db.execute(stmt).scalars().all())

    def update_note(
        self,
        case_id: uuid.UUID,
        note_id: uuid.UUID,
        text: Optional[str] = None,
        note_type: Optional[str] = None,
        actor: str = "investigator",
    ) -> Optional[CaseNoteModel]:
        """Update an existing note."""
        stmt = select(CaseNoteModel).where(
            and_(CaseNoteModel.id == note_id, CaseNoteModel.case_id == case_id)
        )
        note = self.db.execute(stmt).scalar_one_or_none()
        if not note:
            return None

        if text is not None:
            note.text = text.strip()
        if note_type is not None:
            note.note_type = note_type.strip().upper()
        note.updated_at = datetime.now(timezone.utc)

        self.log_activity(
            case_id=case_id,
            event_type="NOTE_UPDATED",
            actor=actor,
            summary=f"Updated note {note_id}.",
            metadata={"note_id": str(note_id)},
        )
        self.db.commit()
        self.db.refresh(note)
        return note

    def delete_note(self, case_id: uuid.UUID, note_id: uuid.UUID, actor: str = "investigator") -> bool:
        """Delete a note."""
        stmt = select(CaseNoteModel).where(
            and_(CaseNoteModel.id == note_id, CaseNoteModel.case_id == case_id)
        )
        note = self.db.execute(stmt).scalar_one_or_none()
        if not note:
            return False

        self.db.delete(note)
        self.log_activity(
            case_id=case_id,
            event_type="NOTE_DELETED",
            actor=actor,
            summary=f"Deleted note {note_id}.",
            metadata={"note_id": str(note_id)},
        )
        self.db.commit()
        return True

    # =========================================================================
    # Action Tasks
    # =========================================================================

    def add_action(
        self,
        case_id: uuid.UUID,
        title: str,
        description: Optional[str] = None,
        priority: str = "MEDIUM",
        assigned_to: Optional[str] = None,
        linked_entity_type: Optional[str] = None,
        linked_entity_id: Optional[str] = None,
        actor: str = "investigator",
    ) -> CaseActionModel:
        """Create a follow-up action task."""
        action = CaseActionModel(
            id=uuid.uuid4(),
            case_id=case_id,
            title=title.strip(),
            description=description.strip() if description else None,
            status="TODO",
            priority=priority.strip().upper(),
            assigned_to=assigned_to.strip() if assigned_to else None,
            linked_entity_type=linked_entity_type,
            linked_entity_id=linked_entity_id,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(action)
        self.db.flush()

        self.log_activity(
            case_id=case_id,
            event_type="ACTION_CREATED",
            actor=actor,
            summary=f"Created task: '{title}' ({priority} priority).",
            metadata={"action_id": str(action.id), "title": title},
        )
        self.db.commit()
        self.db.refresh(action)
        return action

    def list_actions(self, case_id: uuid.UUID) -> List[CaseActionModel]:
        """List action tasks for a case."""
        stmt = (
            select(CaseActionModel)
            .where(CaseActionModel.case_id == case_id)
            .order_by(desc(CaseActionModel.created_at))
        )
        return list(self.db.execute(stmt).scalars().all())

    def update_action(
        self,
        case_id: uuid.UUID,
        action_id: uuid.UUID,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_to: Optional[str] = None,
        actor: str = "investigator",
    ) -> Optional[CaseActionModel]:
        """Update task fields or mark as completed."""
        stmt = select(CaseActionModel).where(
            and_(CaseActionModel.id == action_id, CaseActionModel.case_id == case_id)
        )
        action = self.db.execute(stmt).scalar_one_or_none()
        if not action:
            return None

        status_changed = False
        if title is not None:
            action.title = title.strip()
        if description is not None:
            action.description = description.strip()
        if priority is not None:
            action.priority = priority.strip().upper()
        if assigned_to is not None:
            action.assigned_to = assigned_to.strip()
        if status is not None and status.strip().upper() != action.status:
            old_s = action.status
            new_s = status.strip().upper()
            action.status = new_s
            status_changed = True
            if new_s == "DONE":
                action.completed_at = datetime.now(timezone.utc)
            elif new_s != "DONE":
                action.completed_at = None

        if status_changed and action.status == "DONE":
            self.log_activity(
                case_id=case_id,
                event_type="ACTION_COMPLETED",
                actor=actor,
                summary=f"Completed task: '{action.title}'.",
                metadata={"action_id": str(action_id)},
            )
        elif status_changed:
            self.log_activity(
                case_id=case_id,
                event_type="ACTION_UPDATED",
                actor=actor,
                summary=f"Task '{action.title}' status changed to {action.status}.",
                metadata={"action_id": str(action_id), "status": action.status},
            )

        self.db.commit()
        self.db.refresh(action)
        return action

    # =========================================================================
    # Activity Events Audit Log
    # =========================================================================

    def log_activity(
        self,
        case_id: uuid.UUID,
        event_type: str,
        actor: str,
        summary: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> CaseActivityEventModel:
        """Append an immutable audit event to the case workflow activity log."""
        event = CaseActivityEventModel(
            case_id=case_id,
            event_type=event_type,
            actor=actor.strip(),
            summary=summary.strip(),
            event_metadata=metadata,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(event)
        self.db.flush()
        return event

    def list_timeline(
        self, case_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> List[CaseActivityEventModel]:
        """Retrieve chronological activity log for a case."""
        stmt = (
            select(CaseActivityEventModel)
            .where(CaseActivityEventModel.case_id == case_id)
            .order_by(desc(CaseActivityEventModel.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.execute(stmt).scalars().all())
