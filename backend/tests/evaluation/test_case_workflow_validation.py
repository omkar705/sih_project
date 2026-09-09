"""Tests for Phase 12 human investigator case-workflow validation without source mutation."""

import pytest
import uuid
from sqlalchemy.orm import Session

from app.cases.schemas import (
    CasePriority,
    CaseStatus,
    CreateCaseRequest,
    CaseEntityReferenceCreateRequest,
    CaseFindingReferenceCreateRequest,
    CaseNoteCreateRequest,
    NoteType,
    ReferenceRole,
)
from app.cases.service import CaseService
from app.db.models.blockchain import BlockchainTransactionModel
from app.db.models.cases import InvestigationCaseModel
from app.db.models.intelligence import InvestigativePriorityModel, InvestigativePriorityRunModel


def test_investigator_case_workflow_preserves_source_immutability(clean_db: Session):
    """Verify that case creation, attachment, and note recording is strictly an explicit

    investigator action that NEVER mutates underlying source evidence or priority scores.
    """
    from datetime import datetime, timezone

    # 1. Seed underlying evidence and priority record
    now = datetime.now(timezone.utc)
    tx = BlockchainTransactionModel(
        txid="tx_case_test_100" + "0" * 48,
        canonical_content_hash="c" * 64,
        block_timestamp=now,
        total_input_satoshis=100000,
        total_input_btc=0.001,
        total_output_satoshis=90000,
        total_output_btc=0.0009,
        fee_satoshis=10000,
        fee_btc=0.0001,
        input_count=1,
        output_count=1,
    )
    clean_db.add(tx)
    clean_db.flush()

    prio_run = InvestigativePriorityRunModel(
        pipeline_version="1.0.0",
        started_at=now,
        input_scope={"test": True},
        parameters={},
        status="SUCCESS",
        total_entities_evaluated=1,
    )
    clean_db.add(prio_run)
    clean_db.flush()

    prio = InvestigativePriorityModel(
        priority_run_id=prio_run.id,
        entity_type="TRANSACTION",
        entity_id=tx.txid,
        priority_score=92.50,
        priority_band="CRITICAL",
        priority_rank=1,
        confidence_score=0.95,
        confidence_band="HIGH",
        deterministic_priority_key="key_tx_case" + "0" * 53,
    )
    clean_db.add(prio)
    clean_db.commit()

    initial_tx_fee = tx.fee_satoshis
    initial_priority_score = float(prio.priority_score)
    initial_priority_band = prio.priority_band

    # 2. Investigator initiates explicit case creation workflow
    service = CaseService(clean_db)
    case_resp = service.create_case(
        CreateCaseRequest(
            title="Operation Peel Chain Investigation",
            description="Investigator analysis of high velocity transfer cluster",
            priority=CasePriority.HIGH,
            tags=["peel_chain", "velocity"],
            created_by="analyst_ntro_01",
        )
    )
    case_id = case_resp.id

    assert case_resp.status == CaseStatus.OPEN
    assert case_resp.case_number.startswith("CASE-")

    # 3. Investigator attaches entity reference with approved Phase 11 role
    entity_ref = service.link_entity(
        case_id=case_id,
        req=CaseEntityReferenceCreateRequest(
            entity_type="TRANSACTION",
            entity_id=tx.txid,
            reference_role=ReferenceRole.PRIMARY,
            investigator_note="Identified as central fan-out point in suspicious-like pattern",
            added_by="analyst_ntro_01",
        ),
    )
    assert entity_ref.entity_id == tx.txid
    assert entity_ref.reference_role == ReferenceRole.PRIMARY

    # 4. Investigator attaches finding reference
    finding_ref = service.attach_finding(
        case_id=case_id,
        req=CaseFindingReferenceCreateRequest(
            finding_type="INVESTIGATIVE_PRIORITY",
            source_id=str(prio.id),
            entity_type="TRANSACTION",
            entity_id=tx.txid,
            finding_summary="High priority score from Phase 9 fusion",
            added_by="analyst_ntro_01",
        ),
    )
    assert finding_ref.source_id == str(prio.id)

    # 5. Investigator records hypothesis note
    hypothesis_note = service.add_note(
        case_id=case_id,
        req=CaseNoteCreateRequest(
            note_type=NoteType.HYPOTHESIS,
            text="Hypothesis: Transactions exhibit synchronized rapid relay behavior",
            author="analyst_ntro_01",
        ),
    )
    assert hypothesis_note.note_type == NoteType.HYPOTHESIS

    # 6. VERIFY SOURCE IMMUTABILITY: Underlying evidence and priorities must NOT be altered
    clean_db.expire_all()
    verified_tx = clean_db.query(BlockchainTransactionModel).filter_by(txid=tx.txid).one()
    assert verified_tx.fee_satoshis == initial_tx_fee

    verified_prio = clean_db.query(InvestigativePriorityModel).filter_by(id=prio.id).one()
    assert float(verified_prio.priority_score) == initial_priority_score
    assert verified_prio.priority_band == initial_priority_band
