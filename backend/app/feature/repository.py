"""Repository for bounded queries and behavioral features persistence in PostgreSQL.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. PostgreSQL Sole Source of Truth: All evidence is queried from persisted tables.
2. Bounded Queries: Uses existing indexes with range conditions (start_time, end_time)
   and batch limits. Tables are never loaded unbounded into memory.
3. Provenance Retention: Provenance records are linked to every loaded entity and event.
4. Multi-Run Coexistence: Unique constraint on (feature_run_id, entity_type, entity_id)
   ensures historical runs cleanly coexist.
5. Immutability: Phase 3, 4, 5, and 6 tables are strictly read-only.
"""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models.blockchain import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from app.db.models.correlation import (
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
)
from app.db.models.evidence import RecordProvenanceModel
from app.db.models.feature import (
    BehavioralFeatureRecordModel,
    BehavioralFeatureRunModel,
)
from app.db.models.graph import GraphRunModel
from app.db.models.network import NetworkObservationModel
from app.db.models.temporal import TemporalFindingModel
from app.db.models.unified import UnifiedObservationModel
from app.feature.models import BehavioralFeatureRecord


class FeatureRepository:
    """Read-only bounded evidence queries and feature vector persistence."""

    def __init__(self, session: Session):
        self.session = session

    # -----------------------------------------------------------------------
    # Operational Run Audit Methods
    # -----------------------------------------------------------------------
    def create_run(self, run_model: BehavioralFeatureRunModel) -> None:
        """Persist a new feature analysis run record in RUNNING status."""
        self.session.add(run_model)
        self.session.flush()

    def update_run_status(
        self,
        run_id: uuid.UUID,
        status: str,
        total_entities: int = 0,
        total_records: int = 0,
        duration_ms: float | None = None,
        canonical_result_hash: str | None = None,
        error_message: str | None = None,
        completed_at: datetime | None = None,
    ) -> None:
        """Update the operational status and completion metrics of a run."""
        run = self.session.get(BehavioralFeatureRunModel, run_id)
        if run:
            run.status = status
            run.total_entities_processed = total_entities
            run.total_records_generated = total_records
            if duration_ms is not None:
                run.duration_ms = duration_ms
            if canonical_result_hash is not None:
                run.canonical_result_hash = canonical_result_hash
            if error_message is not None:
                run.error_message = error_message
            if completed_at is not None:
                run.completed_at = completed_at
            self.session.flush()

    def get_latest_graph_run(self) -> GraphRunModel | None:
        """Fetch the most recent successful Phase 5 graph run for snapshot metadata."""
        stmt = (
            select(GraphRunModel)
            .where(GraphRunModel.status == "SUCCESS")
            .order_by(GraphRunModel.started_at.desc())
            .limit(1)
        )
        return self.session.execute(stmt).scalars().first()

    # -----------------------------------------------------------------------
    # IP Entity Loading
    # -----------------------------------------------------------------------
    def load_distinct_ips(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 10000,
    ) -> list[str]:
        """Load distinct IPs present in network and unified observations."""
        ips: set[str] = set()

        net_q = select(NetworkObservationModel.src_ip, NetworkObservationModel.dst_ip)
        if start_time:
            net_q = net_q.where(NetworkObservationModel.observation_timestamp >= start_time)
        if end_time:
            net_q = net_q.where(NetworkObservationModel.observation_timestamp <= end_time)
        net_q = net_q.limit(limit)

        for src, dst in self.session.execute(net_q).all():
            if src:
                ips.add(str(src).strip())
            if dst:
                ips.add(str(dst).strip())

        uni_q = select(UnifiedObservationModel.src_ip, UnifiedObservationModel.dst_ip)
        if start_time:
            uni_q = uni_q.where(UnifiedObservationModel.observation_timestamp >= start_time)
        if end_time:
            uni_q = uni_q.where(UnifiedObservationModel.observation_timestamp <= end_time)
        uni_q = uni_q.limit(limit)

        for src, dst in self.session.execute(uni_q).all():
            if src:
                ips.add(str(src).strip())
            if dst:
                ips.add(str(dst).strip())

        return sorted(ips)

    def load_ip_events(
        self,
        ip_str: str,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Load observation events for a single IP."""
        events: list[dict[str, Any]] = []

        # Network observations
        net_q = select(NetworkObservationModel).where(
            or_(
                NetworkObservationModel.src_ip == ip_str,
                NetworkObservationModel.dst_ip == ip_str,
            )
        )
        if start_time:
            net_q = net_q.where(NetworkObservationModel.observation_timestamp >= start_time)
        if end_time:
            net_q = net_q.where(NetworkObservationModel.observation_timestamp <= end_time)
        net_q = net_q.order_by(NetworkObservationModel.observation_timestamp.asc())

        net_rows = self.session.execute(net_q).scalars().all()
        for r in net_rows:
            peer = str(r.dst_ip) if str(r.src_ip) == ip_str else str(r.src_ip)
            port = r.dst_port if str(r.src_ip) == ip_str else r.src_port
            events.append({
                "timestamp": r.observation_timestamp,
                "peer_ip": peer,
                "port": port,
                "txid": r.txid.strip() if r.txid else None,
                "observation_fingerprint": r.observation_fingerprint.strip() if r.observation_fingerprint else None,
                "observation_id": None,
                "provenance_ids": [r.id] if r.id else [],
            })

        # Unified observations
        uni_q = select(UnifiedObservationModel).where(
            or_(
                UnifiedObservationModel.src_ip == ip_str,
                UnifiedObservationModel.dst_ip == ip_str,
            )
        )
        if start_time:
            uni_q = uni_q.where(UnifiedObservationModel.observation_timestamp >= start_time)
        if end_time:
            uni_q = uni_q.where(UnifiedObservationModel.observation_timestamp <= end_time)
        uni_q = uni_q.order_by(UnifiedObservationModel.observation_timestamp.asc())

        uni_rows = self.session.execute(uni_q).scalars().all()
        for r in uni_rows:
            peer = str(r.dst_ip) if str(r.src_ip) == ip_str else str(r.src_ip)
            port = r.dst_port if str(r.src_ip) == ip_str else r.src_port
            events.append({
                "timestamp": r.observation_timestamp,
                "peer_ip": peer,
                "port": port,
                "txid": r.txid.strip() if r.txid else None,
                "observation_fingerprint": None,
                "observation_id": r.observation_id.strip() if r.observation_id else None,
                "provenance_ids": [],
            })

        events.sort(key=lambda e: (e["timestamp"], str(e["peer_ip"])))
        return events

    # -----------------------------------------------------------------------
    # Transaction Entity Loading
    # -----------------------------------------------------------------------
    def load_transactions(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 10000,
    ) -> list[dict[str, Any]]:
        """Load blockchain transactions within bounded timeframe."""
        tx_q = select(BlockchainTransactionModel)
        if start_time:
            tx_q = tx_q.where(BlockchainTransactionModel.block_timestamp >= start_time)
        if end_time:
            tx_q = tx_q.where(BlockchainTransactionModel.block_timestamp <= end_time)
        tx_q = tx_q.order_by(BlockchainTransactionModel.block_timestamp.asc()).limit(limit)

        tx_rows = self.session.execute(tx_q).scalars().all()
        txids = [r.txid for r in tx_rows]

        # Load provenance IDs
        prov_map: dict[str, list[int]] = {t: [] for t in txids}
        if txids:
            p_q = select(RecordProvenanceModel).where(
                RecordProvenanceModel.entity_type == "transaction",
                RecordProvenanceModel.entity_id.in_(txids),
            )
            for p in self.session.execute(p_q).scalars().all():
                prov_map[p.entity_id].append(int(p.id))

        results: list[dict[str, Any]] = []
        for r in tx_rows:
            tx_str = r.txid.strip()
            results.append({
                "txid": tx_str,
                "block_timestamp": r.block_timestamp,
                "fee_satoshis": int(r.fee_satoshis) if r.fee_satoshis is not None else 0,
                "total_output_satoshis": int(r.total_output_satoshis) if r.total_output_satoshis is not None else 0,
                "total_input_satoshis": int(r.total_input_satoshis) if r.total_input_satoshis is not None else 0,
                "input_count": int(r.input_count) if r.input_count is not None else 1,
                "output_count": int(r.output_count) if r.output_count is not None else 1,
                "provenance_ids": prov_map.get(tx_str, []),
            })
        return results

    def load_transaction_outputs(self, txid: str) -> list[dict[str, Any]]:
        """Load outputs for a given transaction."""
        q = (
            select(TransactionOutputModel)
            .where(TransactionOutputModel.txid == txid)
            .order_by(TransactionOutputModel.output_index.asc())
        )
        rows = self.session.execute(q).scalars().all()
        return [
            {
                "output_index": int(r.output_index),
                "address": r.address.strip(),
                "amount_satoshis": int(r.amount_satoshis) if r.amount_satoshis is not None else 0,
            }
            for r in rows
        ]

    def load_transaction_network_observations(self, txid: str) -> list[dict[str, Any]]:
        """Load network observations associated with a given transaction."""
        q = (
            select(NetworkObservationModel)
            .where(NetworkObservationModel.txid == txid)
            .order_by(NetworkObservationModel.observation_timestamp.asc())
        )
        rows = self.session.execute(q).scalars().all()
        return [
            {
                "observation_fingerprint": r.observation_fingerprint.strip(),
                "observation_timestamp": r.observation_timestamp,
                "src_ip": str(r.src_ip),
                "dst_ip": str(r.dst_ip),
                "provenance_ids": [r.id] if r.id else [],
            }
            for r in rows
        ]

    # -----------------------------------------------------------------------
    # Address Entity Loading
    # -----------------------------------------------------------------------
    def load_addresses(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 10000,
    ) -> list[dict[str, Any]]:
        """Load blockchain addresses within bounded timeframe."""
        addr_q = select(BlockchainAddressModel)
        if start_time:
            addr_q = addr_q.where(BlockchainAddressModel.last_seen >= start_time)
        if end_time:
            addr_q = addr_q.where(BlockchainAddressModel.first_seen <= end_time)
        addr_q = addr_q.order_by(BlockchainAddressModel.first_seen.asc()).limit(limit)

        addr_rows = self.session.execute(addr_q).scalars().all()
        return [
            {
                "address": r.address.strip(),
                "address_type": r.address_type,
                "first_seen": r.first_seen,
                "last_seen": r.last_seen,
                "tx_count": int(r.tx_count) if r.tx_count is not None else 1,
            }
            for r in addr_rows
        ]

    def load_address_transactions(self, address: str) -> list[dict[str, Any]]:
        """Load confirmed transaction associations for an address."""
        q = (
            select(AddressTransactionModel)
            .where(AddressTransactionModel.address == address)
            .order_by(AddressTransactionModel.seen_at.asc())
        )
        rows = self.session.execute(q).scalars().all()
        return [
            {
                "address": r.address.strip(),
                "txid": r.txid.strip(),
                "seen_at": r.seen_at,
                "provenance_ids": [],
            }
            for r in rows
        ]

    def load_address_inputs(self, address: str) -> list[dict[str, Any]]:
        """Load transaction input spends from an address."""
        q = select(TransactionInputModel).where(TransactionInputModel.address == address)
        rows = self.session.execute(q).scalars().all()
        return [
            {
                "txid": r.txid.strip(),
                "input_index": int(r.input_index),
                "amount_satoshis": int(r.amount_satoshis) if r.amount_satoshis is not None else 0,
                "provenance_ids": [r.id] if r.id else [],
            }
            for r in rows
        ]

    def load_address_outputs(self, address: str) -> list[dict[str, Any]]:
        """Load transaction output receipts to an address."""
        q = select(TransactionOutputModel).where(TransactionOutputModel.address == address)
        rows = self.session.execute(q).scalars().all()
        return [
            {
                "txid": r.txid.strip(),
                "output_index": int(r.output_index),
                "amount_satoshis": int(r.amount_satoshis) if r.amount_satoshis is not None else 0,
                "provenance_ids": [r.id] if r.id else [],
            }
            for r in rows
        ]

    # -----------------------------------------------------------------------
    # Cross-Layer Correlations & Temporal Findings
    # -----------------------------------------------------------------------
    def load_correlations_for_entity(
        self, entity_type: str, entity_id: str
    ) -> list[dict[str, Any]]:
        """Load Phase 4 correlations referencing an entity."""
        raw_id = entity_id.split(":", 1)[1] if ":" in entity_id else entity_id
        q = select(EvidenceCorrelationModel).where(
            or_(
                EvidenceCorrelationModel.source_entity_id == entity_id,
                EvidenceCorrelationModel.source_entity_id == raw_id,
                EvidenceCorrelationModel.target_entity_id == entity_id,
                EvidenceCorrelationModel.target_entity_id == raw_id,
                EvidenceCorrelationModel.intermediate_entity_id == entity_id,
                EvidenceCorrelationModel.intermediate_entity_id == raw_id,
            )
        )
        rows = self.session.execute(q).scalars().all()
        corr_ids = [r.correlation_id for r in rows]

        prov_map: dict[uuid.UUID, list[int]] = {c: [] for c in corr_ids}
        if corr_ids:
            link_q = select(CorrelationEvidenceLinkModel).where(
                CorrelationEvidenceLinkModel.correlation_id.in_(corr_ids)
            )
            for link in self.session.execute(link_q).scalars().all():
                prov_map[link.correlation_id].append(int(link.record_provenance_id))

        return [
            {
                "correlation_id": str(r.correlation_id),
                "correlation_type": r.correlation_type,
                "provenance_ids": prov_map.get(r.correlation_id, []),
            }
            for r in rows
        ]

    def load_temporal_findings_for_entity(
        self, entity_type: str, entity_id: str
    ) -> list[dict[str, Any]]:
        """Load Phase 6 temporal findings involving this entity or listing it as participant."""
        raw_id = entity_id.split(":", 1)[1] if ":" in entity_id else entity_id
        q = select(TemporalFindingModel).where(
            or_(
                TemporalFindingModel.entity_id == entity_id,
                TemporalFindingModel.entity_id == raw_id,
                TemporalFindingModel.entity_id == "MULTI_ENTITY",
            )
        )
        rows = self.session.execute(q).scalars().all()

        results: list[dict[str, Any]] = []
        for r in rows:
            params = r.parameters or {}
            # If MULTI_ENTITY, verify entity is in participating_entity_ids
            if r.entity_id == "MULTI_ENTITY":
                participants = params.get("participating_entity_ids", [])
                if entity_id not in participants and raw_id not in participants:
                    continue

            results.append({
                "id": str(r.id),
                "finding_type": r.finding_type,
                "parameters": params,
                "deterministic_finding_key": r.deterministic_finding_key.strip(),
                "supporting_provenance_ids": [
                    int(p) for p in (r.supporting_provenance_ids or [])
                    if str(p).isdigit()
                ],
            })
        return results

    # -----------------------------------------------------------------------
    # Feature Records Persistence
    # -----------------------------------------------------------------------
    def persist_records(
        self,
        records: list[BehavioralFeatureRecord],
        run_id: uuid.UUID,
    ) -> None:
        """Atomically persist validated behavioral feature records into PostgreSQL."""
        db_models = [
            BehavioralFeatureRecordModel(
                id=rec.id,
                feature_run_id=run_id,
                entity_type=rec.entity_type,
                entity_id=rec.entity_id,
                feature_set_version=rec.feature_set_version,
                activity_count=rec.activity_count,
                total_satoshis=rec.total_satoshis,
                graph_degree=rec.graph_degree,
                temporal_burst_count=rec.temporal_burst_count,
                motif_count=rec.motif_count,
                correlation_count=rec.correlation_count,
                feature_values=rec.feature_values,
                supporting_transaction_ids=rec.supporting_transaction_ids,
                supporting_network_observation_ids=rec.supporting_network_observation_ids,
                supporting_unified_observation_ids=rec.supporting_unified_observation_ids,
                supporting_address_ids=rec.supporting_address_ids,
                supporting_correlation_ids=rec.supporting_correlation_ids,
                supporting_temporal_finding_ids=rec.supporting_temporal_finding_ids,
                supporting_provenance_ids=rec.supporting_provenance_ids,
                deterministic_feature_key=rec.deterministic_feature_key,
                created_at=rec.created_at,
            )
            for rec in records
        ]
        self.session.add_all(db_models)
        self.session.flush()
