"""Orchestration service for Phase 4 Cross-Layer Evidence Correlation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Key Invariants:
1. Dual-Transaction Failure Atomicity:
   - Audit run record is registered first with status=RUNNING and completed_at=NULL.
   - Relationship writes execute inside an isolated nested transaction (SAVEPOINT).
   - On failure, relationship writes are rolled back 100%, while the run record
     survives with status=FAILED and the error message recorded.
2. Complete Provenance Preservation:
   - Captures all authoritative record_provenance IDs across runs and files.
3. Explicit Non-Attribution:
   - Evidence linkage co-occurrence only; never implies wallet ownership or person identity.
4. Intermediate TXID Preservation:
   - Multi-hop Network -> Address retains the intermediate transaction TXID.
"""

from datetime import datetime, timezone
import time
from typing import Optional
import uuid

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.correlation.repository import CorrelationRepository
from app.correlation.rules import (
    CorrelationRunStatus,
    CorrelationType,
)
from app.correlation.schemas import CorrelationRunRequest, CorrelationRunSummary
from app.db.models import CorrelationRunModel

logger = get_logger("correlation_service")


class CorrelationEngineService:
    """Service orchestrating cross-layer evidence correlation execution runs."""

    def __init__(self, repository: Optional[CorrelationRepository] = None):
        self.repo = repository or CorrelationRepository()

    def run_correlation(
        self,
        session: Session,
        request: Optional[CorrelationRunRequest] = None,
        raise_on_failure: bool = False,
    ) -> CorrelationRunSummary:
        """Execute a cross-layer correlation run with strict failure atomicity.
        
        Lifecycle:
            RUNNING -> SUCCESS | PARTIAL_SUCCESS | FAILED
        """
        req = request or CorrelationRunRequest()
        run_id = uuid.uuid4()
        start_dt = datetime.now(timezone.utc)
        start_time = time.perf_counter()

        # Step 1: Audit Registration (Survives even if correlation fails)
        run_model = CorrelationRunModel(
            id=run_id,
            rule_version=req.rule_version,
            started_at=start_dt,
            completed_at=None,
            duration_ms=None,
            candidates_evaluated=0,
            correlations_created=0,
            correlations_duplicate=0,
            status=CorrelationRunStatus.RUNNING.value,
            error_message=None,
            run_summary={},
        )
        session.add(run_model)
        session.flush()

        # Step 2: Isolated Execution Block (Savepoint allows atomic rollback of relationship writes)
        savepoint = session.begin_nested()
        try:
            target_types = set(req.correlation_types) if req.correlation_types else set(CorrelationType)

            all_candidates = []

            if CorrelationType.NETWORK_TO_TRANSACTION in target_types:
                all_candidates.extend(self.repo.find_network_to_transaction_candidates(session))

            if CorrelationType.UNIFIED_TO_TRANSACTION in target_types:
                all_candidates.extend(self.repo.find_unified_to_transaction_candidates(session))

            if CorrelationType.TRANSACTION_INPUT_ADDRESS in target_types:
                all_candidates.extend(self.repo.find_transaction_input_address_candidates(session))

            if CorrelationType.TRANSACTION_OUTPUT_ADDRESS in target_types:
                all_candidates.extend(self.repo.find_transaction_output_address_candidates(session))

            if CorrelationType.NETWORK_TO_ADDRESS_DERIVED in target_types:
                all_candidates.extend(self.repo.find_network_to_address_derived_candidates(session))

            if CorrelationType.NETWORK_UNIFIED_MATCH in target_types:
                all_candidates.extend(self.repo.find_network_unified_match_candidates(session))

            candidates_evaluated = len(all_candidates)

            # Persist candidate correlations and M:N provenance links
            created_cnt, dup_cnt, counts_by_type = self.repo.persist_correlations(
                session=session,
                run_id=run_id,
                rule_version=req.rule_version,
                candidates=all_candidates,
            )

            savepoint.commit()

            # Successful completion
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000.0
            completed_dt = datetime.now(timezone.utc)

            run_model.completed_at = completed_dt
            run_model.duration_ms = duration_ms
            run_model.candidates_evaluated = candidates_evaluated
            run_model.correlations_created = created_cnt
            run_model.correlations_duplicate = dup_cnt
            run_model.status = CorrelationRunStatus.SUCCESS.value
            run_model.run_summary = {
                "counts_by_type": counts_by_type,
                "rule_version": req.rule_version,
            }
            session.flush()

            logger.info(
                f"Correlation run {run_id} completed: created={created_cnt}, "
                f"duplicate={dup_cnt}, evaluated={candidates_evaluated} in {duration_ms:.2f}ms"
            )

            return CorrelationRunSummary(
                run_id=run_id,
                rule_version=req.rule_version,
                status=CorrelationRunStatus.SUCCESS.value,
                started_at=start_dt,
                completed_at=completed_dt,
                duration_ms=duration_ms,
                candidates_evaluated=candidates_evaluated,
                correlations_created=created_cnt,
                correlations_duplicate=dup_cnt,
                counts_by_type=counts_by_type,
                error_message=None,
            )

        except Exception as exc:
            # Atomic rollback of all correlation writes
            savepoint.rollback()

            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000.0
            completed_dt = datetime.now(timezone.utc)

            # Update the surviving audit record with failure details
            run_model.completed_at = completed_dt
            run_model.duration_ms = duration_ms
            run_model.status = CorrelationRunStatus.FAILED.value
            run_model.error_message = str(exc)
            run_model.run_summary = {"error": str(exc)}
            session.flush()

            logger.error(f"Correlation run {run_id} failed after {duration_ms:.2f}ms: {exc}")

            if raise_on_failure:
                raise

            return CorrelationRunSummary(
                run_id=run_id,
                rule_version=req.rule_version,
                status=CorrelationRunStatus.FAILED.value,
                started_at=start_dt,
                completed_at=completed_dt,
                duration_ms=duration_ms,
                candidates_evaluated=0,
                correlations_created=0,
                correlations_duplicate=0,
                counts_by_type={},
                error_message=str(exc),
            )
