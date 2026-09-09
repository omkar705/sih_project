"""Service orchestrator for Phase 6 Temporal Intelligence Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Operational Lifecycle:
   - Audit run initialized as RUNNING.
   - On completion -> SUCCESS with findings_count, duration_ms, and canonical_result_hash.
   - On exception -> FAILED with error_message, preserving failure audit log.
2. Idempotency & Multi-Run Support:
   - Successive runs with identical parameters retain deterministic logical finding keys.
   - Run-scoped uniqueness allows multiple runs to cleanly coexist in PostgreSQL.
3. Strict Evidence Grounding & Zero Orphans:
   - All findings pass 13-point validation before persistence.
4. Source Immutability:
   - Phase 3, 4, and 5 tables remain 100% read-only.
"""

from datetime import datetime, timezone
import time
import uuid

from sqlalchemy.orm import Session

from app.db.models.temporal import TemporalAnalysisRunModel
from app.temporal.bursts import detect_activity_bursts
from app.temporal.canonical import compute_canonical_temporal_result_hash
from app.temporal.cooccurrence import analyze_temporal_cooccurrence
from app.temporal.coordination import detect_coordinated_activity
from app.temporal.models import TemporalFinding
from app.temporal.motifs import detect_schema_grounded_motifs
from app.temporal.repeated import detect_repeated_relationships
from app.temporal.repository import TemporalRepository
from app.temporal.schemas import (
    TemporalAnalysisRequest,
    TemporalAnalysisResponse,
    TemporalFindingResponse,
)
from app.temporal.validation import validate_temporal_findings_batch
from app.temporal.value_velocity import analyze_value_velocity
from app.temporal.velocity import analyze_transaction_velocity


class TemporalIntelligenceService:
    """Orchestrator for temporal intelligence analytics and audit logging."""

    def __init__(self, session: Session):
        self.session = session
        self.repo = TemporalRepository(session)

    def execute_analysis(
        self,
        request: TemporalAnalysisRequest,
    ) -> TemporalAnalysisResponse:
        """Execute complete temporal analysis pipeline under dual-transaction audit lifecycle."""
        run_id = uuid.uuid4()
        start_time = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        input_scope = {
            "start_time": request.start_time.isoformat() if request.start_time else None,
            "end_time": request.end_time.isoformat() if request.end_time else None,
        }
        parameters = {
            "window_seconds": float(request.window_seconds),
            "step_seconds": float(request.step_seconds),
            "burst_threshold": int(request.burst_threshold),
            "velocity_rate_threshold": float(request.velocity_rate_threshold),
            "min_value_satoshis": int(request.min_value_satoshis),
            "coordination_min_entities": int(request.coordination_min_entities),
            "min_repetitions": int(request.min_repetitions),
            "analysis_version": request.analysis_version,
        }

        # 1. Initialize operational run audit record
        run_model = TemporalAnalysisRunModel(
            id=run_id,
            analysis_version=request.analysis_version,
            started_at=start_time,
            input_scope=input_scope,
            parameters=parameters,
            status="RUNNING",
        )
        self.repo.create_run(run_model)
        self.session.commit()

        try:
            # 2. Bounded evidence retrieval
            events = self.repo.load_temporal_events(
                start_time=request.start_time,
                end_time=request.end_time,
            )
            correlations = self.repo.load_correlation_records(
                start_time=request.start_time,
                end_time=request.end_time,
            )

            # 3. Analytical analyzers execution
            all_findings: list[TemporalFinding] = []

            # 3.1 Transaction velocity
            vel_findings = analyze_transaction_velocity(
                events=events,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                velocity_rate_threshold=request.velocity_rate_threshold,
            )
            all_findings.extend(vel_findings)

            # 3.2 Value velocity flow
            val_findings = analyze_value_velocity(
                events=events,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                min_satoshis=request.min_value_satoshis,
            )
            all_findings.extend(val_findings)

            # 3.3 Activity bursts
            burst_findings = detect_activity_bursts(
                events=events,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                burst_threshold=request.burst_threshold,
                window_seconds=request.window_seconds,
            )
            all_findings.extend(burst_findings)

            # 3.4 Temporal co-occurrence
            coocc_findings = analyze_temporal_cooccurrence(
                events=events,
                correlation_records=correlations,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                window_seconds=request.window_seconds,
            )
            all_findings.extend(coocc_findings)

            # 3.5 Repeated temporal relationships
            rep_findings = detect_repeated_relationships(
                events=events,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                min_repetitions=request.min_repetitions,
                window_seconds=request.window_seconds,
            )
            all_findings.extend(rep_findings)

            # 3.6 Schema-grounded temporal motifs
            motif_findings = detect_schema_grounded_motifs(
                events=events,
                correlation_records=correlations,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                window_seconds=request.window_seconds,
            )
            all_findings.extend(motif_findings)

            # 3.7 Coordinated activity candidates
            coord_findings = detect_coordinated_activity(
                events=events,
                analysis_run_id=run_id,
                analysis_version=request.analysis_version,
                min_entities=request.coordination_min_entities,
                window_seconds=request.window_seconds,
            )
            all_findings.extend(coord_findings)

            # 4. Deduplicate findings within this run by deterministic_finding_key
            dedup_findings: dict[str, TemporalFinding] = {}
            for f in all_findings:
                if f.deterministic_finding_key not in dedup_findings:
                    dedup_findings[f.deterministic_finding_key] = f
            final_findings = list(dedup_findings.values())

            # 5. 13-Point Forensic Validation
            validate_temporal_findings_batch(final_findings, request.analysis_version)

            # 6. Canonical Result Hash Computation
            result_hash = compute_canonical_temporal_result_hash(
                algorithm_version=request.analysis_version,
                analysis_parameters=parameters,
                input_scope=input_scope,
                findings=final_findings,
            )

            # 7. Persist findings atomically
            self.repo.persist_findings(final_findings, run_id)

            duration_ms = (time.perf_counter() - t0) * 1000.0
            completed_time = datetime.now(timezone.utc)

            # 8. Update run model to SUCCESS
            self.repo.update_run_status(
                run_id=run_id,
                status="SUCCESS",
                findings_count=len(final_findings),
                duration_ms=duration_ms,
                canonical_result_hash=result_hash,
                completed_at=completed_time,
            )
            self.session.commit()

            return TemporalAnalysisResponse(
                run_id=run_id,
                status="SUCCESS",
                analysis_version=request.analysis_version,
                findings_count=len(final_findings),
                canonical_result_hash=result_hash,
                duration_ms=duration_ms,
                findings=[TemporalFindingResponse.model_validate(f) for f in final_findings],
            )

        except Exception as exc:
            self.session.rollback()
            duration_ms = (time.perf_counter() - t0) * 1000.0
            completed_time = datetime.now(timezone.utc)
            # Record failure in audit table
            self.repo.update_run_status(
                run_id=run_id,
                status="FAILED",
                error_message=str(exc),
                duration_ms=duration_ms,
                completed_at=completed_time,
            )
            self.session.commit()
            raise
