"""Service orchestrator for Phase 7 Behavioral Feature Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Operational Lifecycle:
   - Audit run initialized as RUNNING.
   - On completion -> SUCCESS with counts, duration_ms, and canonical_result_hash.
   - On exception -> FAILED with error_message, preserving failure audit log.
2. Multi-Run Coexistence:
   - Successive runs cleanly coexist via run-scoped uniqueness.
   - No silent overwrites of historical feature records.
3. Strict Evidence Grounding & Zero Orphans:
   - All records pass 15-point forensic validation before persistence.
4. Source Immutability & Graph Non-Mutation:
   - Phase 3, 4, 5, and 6 tables remain 100% read-only.
   - NetworkX graph is purely read-only during feature extraction.
"""

from datetime import datetime, timezone
import time
from typing import Any
import uuid

import networkx as nx
from sqlalchemy.orm import Session

from app.db.models.feature import BehavioralFeatureRunModel
from app.feature.canonical import compute_canonical_feature_result_hash
from app.feature.extractors.address_features import extract_address_features
from app.feature.extractors.ip_features import extract_ip_features
from app.feature.extractors.tx_features import extract_tx_features
from app.feature.models import BehavioralFeatureRecord
from app.feature.repository import FeatureRepository
from app.feature.schemas import (
    BehavioralFeatureRecordResponse,
    FeatureExtractionRequest,
    FeatureExtractionResponse,
)
from app.feature.validation import validate_feature_records_batch
from app.graph.builder import EvidenceGraphBuilder


class BehavioralFeatureService:
    """Orchestrator for behavioral feature extraction and audit logging."""

    def __init__(self, session: Session):
        self.session = session
        self.repo = FeatureRepository(session)

    def execute_feature_extraction(
        self,
        request: FeatureExtractionRequest,
        graph_override: nx.MultiDiGraph | None = None,
    ) -> FeatureExtractionResponse:
        """Execute complete behavioral feature extraction pipeline under dual-transaction audit lifecycle."""
        run_id = uuid.uuid4()
        start_time = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        input_scope = {
            "start_time": request.start_time.isoformat() if request.start_time else None,
            "end_time": request.end_time.isoformat() if request.end_time else None,
            "entity_types": sorted(request.entity_types),
        }

        # 1. Graph Snapshot State Acquisition (Read-only)
        canonical_graph_hash: str | None = None
        graph: nx.MultiDiGraph | None = None

        if graph_override is not None:
            graph = graph_override
            canonical_graph_hash = "manual_override"
        else:
            try:
                builder = EvidenceGraphBuilder()
                proj = builder.build_projection(self.session)
                graph = proj.graph
                canonical_graph_hash = proj.canonical_hash
            except Exception:
                # If database has no graph data yet, graph remains None
                graph = None
                canonical_graph_hash = None

        latest_graph_run = self.repo.get_latest_graph_run()
        graph_run_id_str = str(latest_graph_run.id) if latest_graph_run else None

        parameters = {
            "feature_set_version": request.feature_set_version,
            "algorithm_version": request.algorithm_version,
            "batch_size": request.batch_size,
            "canonical_graph_hash": canonical_graph_hash,
            "graph_run_id": graph_run_id_str,
        }

        # 2. Initialize operational run audit record
        run_model = BehavioralFeatureRunModel(
            id=run_id,
            feature_set_version=request.feature_set_version,
            algorithm_version=request.algorithm_version,
            started_at=start_time,
            input_scope=input_scope,
            parameters=parameters,
            status="RUNNING",
        )
        self.repo.create_run(run_model)
        self.session.commit()

        try:
            # Validate requested entity types
            for etype in request.entity_types:
                if etype not in ("IP", "TRANSACTION", "ADDRESS"):
                    raise ValueError(
                        f"Unsupported entity type '{etype}' in feature extraction request. "
                        f"Must be 'IP', 'TRANSACTION', or 'ADDRESS'."
                    )

            records: list[BehavioralFeatureRecord] = []
            total_entities = 0

            # 3.1 Extract IP Features
            if "IP" in request.entity_types:
                ips = self.repo.load_distinct_ips(
                    start_time=request.start_time,
                    end_time=request.end_time,
                    limit=request.batch_size,
                )
                total_entities += len(ips)
                for ip_str in ips:
                    events = self.repo.load_ip_events(
                        ip_str,
                        start_time=request.start_time,
                        end_time=request.end_time,
                    )
                    corrs = self.repo.load_correlations_for_entity("IP", f"ip:{ip_str}")
                    temps = self.repo.load_temporal_findings_for_entity("IP", f"ip:{ip_str}")
                    rec = extract_ip_features(
                        ip_str=ip_str,
                        feature_run_id=run_id,
                        feature_set_version=request.feature_set_version,
                        events=events,
                        graph=graph,
                        correlations=corrs,
                        temporal_findings=temps,
                    )
                    records.append(rec)

            # 3.2 Extract Transaction Features
            if "TRANSACTION" in request.entity_types:
                txs = self.repo.load_transactions(
                    start_time=request.start_time,
                    end_time=request.end_time,
                    limit=request.batch_size,
                )
                total_entities += len(txs)
                for tx in txs:
                    txid = tx["txid"]
                    outputs = self.repo.load_transaction_outputs(txid)
                    net_obs = self.repo.load_transaction_network_observations(txid)
                    corrs = self.repo.load_correlations_for_entity("TRANSACTION", f"tx:{txid}")
                    temps = self.repo.load_temporal_findings_for_entity("TRANSACTION", f"tx:{txid}")
                    rec = extract_tx_features(
                        txid_str=txid,
                        feature_run_id=run_id,
                        feature_set_version=request.feature_set_version,
                        tx_record=tx,
                        output_records=outputs,
                        network_observations=net_obs,
                        graph=graph,
                        correlations=corrs,
                        temporal_findings=temps,
                    )
                    records.append(rec)

            # 3.3 Extract Address Features
            if "ADDRESS" in request.entity_types:
                addrs = self.repo.load_addresses(
                    start_time=request.start_time,
                    end_time=request.end_time,
                    limit=request.batch_size,
                )
                total_entities += len(addrs)
                for addr in addrs:
                    address_str = addr["address"]
                    tx_hist = self.repo.load_address_transactions(address_str)
                    inps = self.repo.load_address_inputs(address_str)
                    outs = self.repo.load_address_outputs(address_str)
                    corrs = self.repo.load_correlations_for_entity("ADDRESS", f"address:{address_str}")
                    temps = self.repo.load_temporal_findings_for_entity("ADDRESS", f"address:{address_str}")
                    rec = extract_address_features(
                        address_str=address_str,
                        feature_run_id=run_id,
                        feature_set_version=request.feature_set_version,
                        address_record=addr,
                        tx_history=tx_hist,
                        input_records=inps,
                        output_records=outs,
                        graph=graph,
                        correlations=corrs,
                        temporal_findings=temps,
                    )
                    records.append(rec)

            # 4. 15-Point Forensic Validation
            validate_feature_records_batch(records)

            # 5. Compute Deterministic Canonical Result Hash
            result_hash = compute_canonical_feature_result_hash(
                feature_set_version=request.feature_set_version,
                algorithm_version=request.algorithm_version,
                parameters=parameters,
                input_scope=input_scope,
                records=records,
            )

            # 6. Persist records atomically
            self.repo.persist_records(records, run_id)

            duration_ms = (time.perf_counter() - t0) * 1000.0
            completed_time = datetime.now(timezone.utc)

            # 7. Update operational run record to SUCCESS
            self.repo.update_run_status(
                run_id=run_id,
                status="SUCCESS",
                total_entities=total_entities,
                total_records=len(records),
                duration_ms=duration_ms,
                canonical_result_hash=result_hash,
                completed_at=completed_time,
            )
            self.session.commit()

            return FeatureExtractionResponse(
                run_id=run_id,
                status="SUCCESS",
                feature_set_version=request.feature_set_version,
                algorithm_version=request.algorithm_version,
                total_entities_processed=total_entities,
                total_records_generated=len(records),
                canonical_result_hash=result_hash,
                duration_ms=duration_ms,
                records=[
                    BehavioralFeatureRecordResponse.model_validate(r)
                    for r in records
                ],
            )

        except Exception as exc:
            self.session.rollback()
            duration_ms = (time.perf_counter() - t0) * 1000.0
            completed_time = datetime.now(timezone.utc)
            self.repo.update_run_status(
                run_id=run_id,
                status="FAILED",
                error_message=str(exc),
                duration_ms=duration_ms,
                completed_at=completed_time,
            )
            self.session.commit()
            raise
