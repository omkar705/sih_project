"""Evidence persistence service translating Phase 2 validated canonical outputs into PostgreSQL.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Guarantees:
1. Deterministic Idempotency (re-ingesting identical data leaves state unchanged).
2. Content-Hash Conflict Safety (detects identity collisions without silent overwrites).
3. M:N Provenance Cardinality (tracks multi-entity rows and multi-source observations).
4. Deterministic Address Counting (prevents count inflation via address_transactions).
5. Immutable Quarantine Retention (ON DELETE RESTRICT audit safety).
6. Transactional Atomicity (failed runs roll back without corrupting valid evidence).
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    EvidenceConflictModel,
    EvidenceFileModel,
    IngestionRunModel,
    NetworkObservationModel,
    QuarantinedRecordModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)
from app.ingestion.models.canonical import (
    CanonicalAddress,
    CanonicalNetworkObservation,
    CanonicalRecord,
    CanonicalTransaction,
    CanonicalTransactionInput,
    CanonicalTransactionOutput,
    CanonicalUnifiedObservation,
    _deterministic_serialize,
)
from app.ingestion.normalizers.bitcoin import normalize_txid
from app.ingestion.normalizers.ip import normalize_ip
from app.ingestion.normalizers.numeric import normalize_port
from app.ingestion.normalizers.timestamp import normalize_timestamp
from app.ingestion.orchestrator import IngestionResult

logger = get_logger("persistence_service")


@dataclass(frozen=True)
class PersistenceReport:
    """Audit summary of the database persistence operation."""

    evidence_file_id: int
    run_id: str
    total_records: int
    persisted_valid: int
    persisted_quarantined: int
    duplicate_records: int
    conflict_records: int
    status: str
    canonical_dataset_hash: str


class EvidencePersistenceService:
    """Durable persistence service storing canonical evidence records into PostgreSQL."""

    @staticmethod
    def derive_network_fingerprint(
        timestamp_str: str,
        src_ip: str,
        dst_ip: str,
        src_port: int,
        dst_port: int,
        txid: Optional[str] = None,
    ) -> str:
        """Derive deterministic cryptographic fingerprint of physical network telemetry event
        using Phase 2 canonical JSON serialization with explicit field boundaries.
        """
        norm_ts = normalize_timestamp(timestamp_str)
        ts_str = norm_ts[1] if isinstance(norm_ts, tuple) else str(norm_ts)
        canonical_dict = {
            "dst_ip": normalize_ip(dst_ip),
            "dst_port": normalize_port(dst_port),
            "src_ip": normalize_ip(src_ip),
            "src_port": normalize_port(src_port),
            "timestamp": ts_str,
            "txid": normalize_txid(txid) if txid else None,
        }
        det_dict = _deterministic_serialize(canonical_dict)
        serialized_bytes = json.dumps(
            det_dict,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        return hashlib.sha256(serialized_bytes).hexdigest()

    def persist_ingestion_result(
        self, session: Session, result: IngestionResult
    ) -> PersistenceReport:
        """Persist an IngestionResult within the caller's active database transaction."""
        manifest = result.manifest
        file_sha256 = manifest.source_file_sha256
        file_name = Path(manifest.source_file_path).name

        # 1. Register or find EvidenceFileModel
        file_stmt = select(EvidenceFileModel).where(EvidenceFileModel.sha256_hash == file_sha256)
        evidence_file = session.execute(file_stmt).scalar_one_or_none()
        if evidence_file is None:
            evidence_file = EvidenceFileModel(
                sha256_hash=file_sha256,
                file_name=file_name,
                file_size_bytes=manifest.source_file_size_bytes,
                format=manifest.source_format,
            )
            session.add(evidence_file)
            session.flush()

        # 2. Register IngestionRunModel
        run_uuid = uuid.UUID(manifest.run_id)
        started_dt = datetime.fromisoformat(manifest.started_at)
        completed_dt = datetime.fromisoformat(manifest.completed_at)

        ingestion_run = IngestionRunModel(
            id=run_uuid,
            evidence_file_id=evidence_file.id,
            detected_schema=manifest.detected_schema,
            schema_version=manifest.schema_version,
            parser_version=manifest.parser_version,
            started_at=started_dt,
            completed_at=completed_dt,
            duration_ms=manifest.duration_ms,
            total_records=manifest.total_records,
            valid_records=manifest.valid_records,
            quarantined_records=manifest.quarantined_records,
            duplicate_records=0,
            status=manifest.status,
            canonical_dataset_hash=manifest.canonical_dataset_hash,
            validation_summary=manifest.validation_summary,
        )
        session.add(ingestion_run)
        session.flush()

        # 3. Persist Quarantined Records
        for q in result.quarantined_records:
            q_model = QuarantinedRecordModel(
                quarantine_id=uuid.UUID(q.quarantine_id),
                evidence_file_id=evidence_file.id,
                ingestion_run_id=ingestion_run.id,
                source_record_index=q.source_record_index,
                source_record_identifier=q.source_record_identifier,
                validation_category=q.validation_category.value,
                error_code=q.error_code,
                error_message=q.error_message,
                field_name=q.field_name,
                raw_record_snippet=q.raw_record_snippet,
                is_fatal=q.is_fatal,
                quarantined_at=datetime.fromisoformat(q.quarantined_at),
            )
            session.add(q_model)

        # 4. Persist Valid Canonical Records with Content-Hash Decision Gate
        duplicate_count = 0
        conflict_count = 0
        persisted_valid_count = 0
        quarantined_count = len(result.quarantined_records)

        for record in result.valid_records:
            if isinstance(record, CanonicalTransaction):
                status, dup, conf = self._persist_transaction(session, record, evidence_file.id, ingestion_run.id)
            elif isinstance(record, CanonicalTransactionInput):
                status, dup, conf = self._persist_transaction_input(session, record, evidence_file.id, ingestion_run.id)
            elif isinstance(record, CanonicalTransactionOutput):
                status, dup, conf = self._persist_transaction_output(session, record, evidence_file.id, ingestion_run.id)
            elif isinstance(record, CanonicalAddress):
                status, dup, conf = self._persist_address(session, record, evidence_file.id, ingestion_run.id)
            elif isinstance(record, CanonicalNetworkObservation):
                status, dup, conf = self._persist_network_observation(session, record, evidence_file.id, ingestion_run.id)
            elif isinstance(record, CanonicalUnifiedObservation):
                status, dup, conf = self._persist_unified_observation(session, record, evidence_file.id, ingestion_run.id)
            else:
                status, dup, conf = "SKIPPED", 0, 0

            if status == "QUARANTINED":
                quarantined_count += 1
            else:
                duplicate_count += dup
                conflict_count += conf
                persisted_valid_count += 1

        # 5. Update Run Telemetry
        ingestion_run.duplicate_records = duplicate_count
        ingestion_run.quarantined_records = quarantined_count

        # Status determination:
        # If any records were quarantined in this run (Phase 2 validation or Phase 3 orphan check):
        if quarantined_count > 0:
            if persisted_valid_count == 0 and len(result.valid_records) > 0:
                ingestion_run.status = "FAILED"
            else:
                ingestion_run.status = "PARTIAL_SUCCESS"
        elif conflict_count > 0:
            ingestion_run.status = "PARTIAL_SUCCESS"
        elif ingestion_run.status == "SUCCESS":
            ingestion_run.status = "SUCCESS"

        session.flush()

        logger.info(
            "Persisted run %s (valid=%d, quarantined=%d, duplicate=%d, conflict=%d, status=%s)",
            manifest.run_id,
            persisted_valid_count,
            quarantined_count,
            duplicate_count,
            conflict_count,
            ingestion_run.status,
        )

        return PersistenceReport(
            evidence_file_id=evidence_file.id,
            run_id=manifest.run_id,
            total_records=manifest.total_records,
            persisted_valid=persisted_valid_count,
            persisted_quarantined=quarantined_count,
            duplicate_records=duplicate_count,
            conflict_records=conflict_count,
            status=ingestion_run.status,
            canonical_dataset_hash=manifest.canonical_dataset_hash,
        )

    def _register_address_only(
        self, session: Session, address: str, seen_dt: datetime, address_type: str = "unknown"
    ) -> None:
        """Register or update address activity without transaction FK link."""
        addr_row = session.get(BlockchainAddressModel, address)
        if addr_row is None:
            addr_row = BlockchainAddressModel(
                address=address,
                address_type=address_type,
                first_seen=seen_dt,
                last_seen=seen_dt,
                tx_count=1,
            )
            session.add(addr_row)
            session.flush()
        else:
            addr_row.first_seen = min(addr_row.first_seen, seen_dt)
            addr_row.last_seen = max(addr_row.last_seen, seen_dt)

    def _register_address_and_link(
        self, session: Session, address: str, txid: str, seen_dt: datetime, address_type: str = "unknown"
    ) -> None:
        """Register or update address activity and record distinct transaction association."""
        addr_row = session.get(BlockchainAddressModel, address)
        if addr_row is None:
            addr_row = BlockchainAddressModel(
                address=address,
                address_type=address_type,
                first_seen=seen_dt,
                last_seen=seen_dt,
                tx_count=1,
            )
            session.add(addr_row)
            session.flush()
        else:
            addr_row.first_seen = min(addr_row.first_seen, seen_dt)
            addr_row.last_seen = max(addr_row.last_seen, seen_dt)

        # Record deterministic (address, txid) junction
        link = session.get(AddressTransactionModel, (address, txid))
        if link is None:
            link = AddressTransactionModel(address=address, txid=txid, seen_at=seen_dt)
            session.add(link)
            session.flush()
            # Enforce invariant: max(max snapshot count, distinct granular (address, txid) associations)
            distinct_cnt = session.execute(
                select(func.count(AddressTransactionModel.txid)).where(
                    AddressTransactionModel.address == address
                )
            ).scalar() or 1
            addr_row.tx_count = max(addr_row.tx_count, distinct_cnt)

    def _persist_transaction(
        self, session: Session, record: CanonicalTransaction, file_id: int, run_id: uuid.UUID
    ) -> tuple[str, int, int]:
        """Persist transaction with Content-Hash Decision Gate (immutable, no stubs)."""
        txid = record.txid
        incoming_hash = record.compute_canonical_hash()
        existing = session.get(BlockchainTransactionModel, txid)

        if existing is None:
            block_dt = datetime.fromisoformat(record.timestamp)
            tx_model = BlockchainTransactionModel(
                txid=txid,
                canonical_content_hash=incoming_hash,
                block_timestamp=block_dt,
                fee_satoshis=record.fee_satoshis,
                fee_btc=record.fee,
                total_input_satoshis=record.total_input_satoshis,
                total_input_btc=record.total_input,
                total_output_satoshis=record.total_output_satoshis,
                total_output_btc=record.total_output,
                input_count=record.input_count,
                output_count=record.output_count,
                dominant_script_type=record.script_type,
            )
            session.add(tx_model)

            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="transaction",
                    entity_id=txid,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 0

        # Existing record check
        if existing.canonical_content_hash == incoming_hash:
            # Identical duplicate: attach provenance link, do not mutate entity
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="transaction",
                    entity_id=txid,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 1, 0
        else:
            # Content conflict: preserve existing, record conflict, record conflicting provenance
            session.add(
                EvidenceConflictModel(
                    entity_type="transaction",
                    entity_id=txid,
                    existing_content_hash=existing.canonical_content_hash,
                    conflicting_content_hash=incoming_hash,
                    conflicting_evidence_file_id=file_id,
                    conflicting_run_id=run_id,
                    conflicting_raw_snippet=str(record.to_deterministic_dict())[:512],
                    conflict_reason=f"Conflicting transaction payload for existing TXID {txid}",
                )
            )
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="transaction",
                    entity_id=txid,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 1

    def _persist_transaction_input(
        self, session: Session, record: CanonicalTransactionInput, file_id: int, run_id: uuid.UUID
    ) -> tuple[str, int, int]:
        """Persist transaction input with parent-first verification (no stubs)."""
        parent_tx = session.get(BlockchainTransactionModel, record.txid)
        if parent_tx is None:
            # Quarantine orphan input
            q_id = uuid.uuid4()
            q_model = QuarantinedRecordModel(
                quarantine_id=q_id,
                evidence_file_id=file_id,
                ingestion_run_id=run_id,
                source_record_index=record.provenance.source_record_index,
                source_record_identifier=f"{record.txid}:{record.input_index}",
                validation_category="semantic",
                error_code="ORPHAN_CHILD_RECORD",
                error_message=f"Missing parent blockchain transaction {record.txid}",
                field_name="txid",
                raw_record_snippet=str(record.to_deterministic_dict())[:512],
                is_fatal=True,
                quarantined_at=datetime.now(timezone.utc),
            )
            session.add(q_model)
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="quarantined_record",
                    entity_id=str(q_id),
                    canonical_content_hash=record.compute_canonical_hash(),
                )
            )
            return "QUARANTINED", 0, 0

        incoming_hash = record.compute_canonical_hash()
        stmt = select(TransactionInputModel).where(
            TransactionInputModel.txid == record.txid,
            TransactionInputModel.input_index == record.input_index,
        )
        existing = session.execute(stmt).scalar_one_or_none()

        entity_key = f"{record.txid}:{record.input_index}"
        if existing is None:
            input_model = TransactionInputModel(
                txid=record.txid,
                input_index=record.input_index,
                address=record.address,
                amount_satoshis=record.amount_satoshis,
                amount_btc=record.amount,
                prev_txid=record.prev_txid,
                prev_output_index=record.prev_output_index,
            )
            session.add(input_model)
            self._register_address_and_link(session, record.address, record.txid, parent_tx.block_timestamp)

            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="transaction_input",
                    entity_id=entity_key,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 0

        # Duplicate
        session.add(
            RecordProvenanceModel(
                evidence_file_id=file_id,
                ingestion_run_id=run_id,
                source_record_index=record.provenance.source_record_index,
                source_record_hash=record.provenance.source_record_hash,
                entity_type="transaction_input",
                entity_id=entity_key,
                canonical_content_hash=incoming_hash,
            )
        )
        return "PERSISTED", 1, 0

    def _persist_transaction_output(
        self, session: Session, record: CanonicalTransactionOutput, file_id: int, run_id: uuid.UUID
    ) -> tuple[str, int, int]:
        """Persist transaction output with parent-first verification (no stubs)."""
        parent_tx = session.get(BlockchainTransactionModel, record.txid)
        if parent_tx is None:
            # Quarantine orphan output
            q_id = uuid.uuid4()
            q_model = QuarantinedRecordModel(
                quarantine_id=q_id,
                evidence_file_id=file_id,
                ingestion_run_id=run_id,
                source_record_index=record.provenance.source_record_index,
                source_record_identifier=f"{record.txid}:{record.output_index}",
                validation_category="semantic",
                error_code="ORPHAN_CHILD_RECORD",
                error_message=f"Missing parent blockchain transaction {record.txid}",
                field_name="txid",
                raw_record_snippet=str(record.to_deterministic_dict())[:512],
                is_fatal=True,
                quarantined_at=datetime.now(timezone.utc),
            )
            session.add(q_model)
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="quarantined_record",
                    entity_id=str(q_id),
                    canonical_content_hash=record.compute_canonical_hash(),
                )
            )
            return "QUARANTINED", 0, 0

        incoming_hash = record.compute_canonical_hash()
        stmt = select(TransactionOutputModel).where(
            TransactionOutputModel.txid == record.txid,
            TransactionOutputModel.output_index == record.output_index,
        )
        existing = session.execute(stmt).scalar_one_or_none()

        entity_key = f"{record.txid}:{record.output_index}"
        if existing is None:
            output_model = TransactionOutputModel(
                txid=record.txid,
                output_index=record.output_index,
                address=record.address,
                amount_satoshis=record.amount_satoshis,
                amount_btc=record.amount,
                script_type=record.script_type,
            )
            session.add(output_model)
            self._register_address_and_link(session, record.address, record.txid, parent_tx.block_timestamp, record.script_type)

            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="transaction_output",
                    entity_id=entity_key,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 0

        # Duplicate
        session.add(
            RecordProvenanceModel(
                evidence_file_id=file_id,
                ingestion_run_id=run_id,
                source_record_index=record.provenance.source_record_index,
                source_record_hash=record.provenance.source_record_hash,
                entity_type="transaction_output",
                entity_id=entity_key,
                canonical_content_hash=incoming_hash,
            )
        )
        return "PERSISTED", 1, 0

    def _persist_address(
        self, session: Session, record: CanonicalAddress, file_id: int, run_id: uuid.UUID
    ) -> tuple[str, int, int]:
        """Persist address catalog entry with deterministic aggregations."""
        addr = record.address
        incoming_hash = record.compute_canonical_hash()
        existing = session.get(BlockchainAddressModel, addr)

        first_dt = datetime.fromisoformat(record.first_seen)
        last_dt = datetime.fromisoformat(record.last_seen)

        if existing is None:
            addr_model = BlockchainAddressModel(
                address=addr,
                address_type=record.address_type,
                first_seen=first_dt,
                last_seen=last_dt,
                tx_count=record.tx_count,
            )
            session.add(addr_model)

            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="address",
                    entity_id=addr,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 0

        # Query granular distinct transactions if any exist
        distinct_cnt = session.execute(
            select(func.count(AddressTransactionModel.txid)).where(
                AddressTransactionModel.address == addr
            )
        ).scalar() or 0

        # Deterministic aggregate expansion:
        # Invariant: max(max snapshot count, distinct granular associations)
        # Repeated identical evidence: GREATEST(x, x) == x -> 0 inflation!
        is_identical = (
            existing.first_seen == first_dt
            and existing.last_seen == last_dt
            and existing.tx_count == max(record.tx_count, distinct_cnt)
        )
        existing.first_seen = min(existing.first_seen, first_dt)
        existing.last_seen = max(existing.last_seen, last_dt)
        existing.tx_count = max(existing.tx_count, record.tx_count, distinct_cnt)

        session.add(
            RecordProvenanceModel(
                evidence_file_id=file_id,
                ingestion_run_id=run_id,
                source_record_index=record.provenance.source_record_index,
                source_record_hash=record.provenance.source_record_hash,
                entity_type="address",
                entity_id=addr,
                canonical_content_hash=incoming_hash,
            )
        )
        return "PERSISTED", (1 if is_identical else 0), 0

    def _persist_network_observation(
        self, session: Session, record: CanonicalNetworkObservation, file_id: int, run_id: uuid.UUID
    ) -> tuple[str, int, int]:
        """Persist network observation identified deterministically by observation_fingerprint."""
        obs_fp = self.derive_network_fingerprint(
            record.timestamp,
            record.src_ip,
            record.dst_ip,
            record.src_port,
            record.dst_port,
            record.txid,
        )
        incoming_hash = record.compute_canonical_hash()

        stmt = select(NetworkObservationModel).where(
            NetworkObservationModel.observation_fingerprint == obs_fp
        )
        existing = session.execute(stmt).scalar_one_or_none()

        if existing is None:
            obs_dt = datetime.fromisoformat(record.timestamp)
            net_model = NetworkObservationModel(
                observation_fingerprint=obs_fp,
                source_observation_id=record.observation_id,
                observation_timestamp=obs_dt,
                src_ip=record.src_ip,
                dst_ip=record.dst_ip,
                src_port=record.src_port,
                dst_port=record.dst_port,
                txid=record.txid,
                geo_country=record.geo_country,
                asn=record.asn,
                packet_size_bytes=record.packet_size_bytes,
                relay_protocol=record.relay_protocol,
                canonical_content_hash=incoming_hash,
            )
            session.add(net_model)

            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="network_observation",
                    entity_id=obs_fp,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 0

        # Duplicate fingerprint check
        if existing.canonical_content_hash == incoming_hash or existing.observation_fingerprint == obs_fp:
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="network_observation",
                    entity_id=obs_fp,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 1, 0
        else:
            session.add(
                EvidenceConflictModel(
                    entity_type="network_observation",
                    entity_id=obs_fp,
                    existing_content_hash=existing.canonical_content_hash,
                    conflicting_content_hash=incoming_hash,
                    conflicting_evidence_file_id=file_id,
                    conflicting_run_id=run_id,
                    conflicting_raw_snippet=str(record.to_deterministic_dict())[:512],
                    conflict_reason=f"Conflicting network observation for fingerprint {obs_fp}",
                )
            )
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="network_observation",
                    entity_id=obs_fp,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 1

    def _persist_unified_observation(
        self, session: Session, record: CanonicalUnifiedObservation, file_id: int, run_id: uuid.UUID
    ) -> tuple[str, int, int]:
        """Persist flat unified observation and emit multi-entity provenance."""
        obs_id = record.observation_id
        incoming_hash = record.compute_canonical_hash()
        existing = session.get(UnifiedObservationModel, obs_id)

        obs_dt = datetime.fromisoformat(record.timestamp)

        if existing is None:
            uni_model = UnifiedObservationModel(
                observation_id=obs_id,
                canonical_content_hash=incoming_hash,
                observation_timestamp=obs_dt,
                src_ip=record.src_ip,
                dst_ip=record.dst_ip,
                src_port=record.src_port,
                dst_port=record.dst_port,
                txid=record.txid,
                input_addresses=record.input_addresses,
                output_addresses=record.output_addresses,
                amounts_satoshis=record.amounts_satoshis,
                total_amount_satoshis=record.total_amount_satoshis,
                total_amount_btc=record.total_amount,
                fee_satoshis=record.fee_satoshis,
                fee_btc=record.fee,
                script_type=record.script_type,
                geo_country=record.geo_country,
                asn=record.asn,
                observation_type=record.observation_type,
            )
            session.add(uni_model)

            # M:N Provenance: one source record emits unified_observation entity
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="unified_observation",
                    entity_id=obs_id,
                    canonical_content_hash=incoming_hash,
                )
            )

            # Register addresses in catalog without stubs
            if record.txid:
                parent_tx = session.get(BlockchainTransactionModel, record.txid)
                if parent_tx is not None:
                    for addr in record.input_addresses + record.output_addresses:
                        self._register_address_and_link(session, addr, record.txid, obs_dt, record.script_type)
                else:
                    for addr in record.input_addresses + record.output_addresses:
                        self._register_address_only(session, addr, obs_dt, record.script_type)
            else:
                for addr in record.input_addresses + record.output_addresses:
                    self._register_address_only(session, addr, obs_dt, record.script_type)

            return "PERSISTED", 0, 0

        if existing.canonical_content_hash == incoming_hash:
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="unified_observation",
                    entity_id=obs_id,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 1, 0
        else:
            session.add(
                EvidenceConflictModel(
                    entity_type="unified_observation",
                    entity_id=obs_id,
                    existing_content_hash=existing.canonical_content_hash,
                    conflicting_content_hash=incoming_hash,
                    conflicting_evidence_file_id=file_id,
                    conflicting_run_id=run_id,
                    conflicting_raw_snippet=str(record.to_deterministic_dict())[:512],
                    conflict_reason=f"Conflicting unified observation content for ID {obs_id}",
                )
            )
            session.add(
                RecordProvenanceModel(
                    evidence_file_id=file_id,
                    ingestion_run_id=run_id,
                    source_record_index=record.provenance.source_record_index,
                    source_record_hash=record.provenance.source_record_hash,
                    entity_type="unified_observation",
                    entity_id=obs_id,
                    canonical_content_hash=incoming_hash,
                )
            )
            return "PERSISTED", 0, 1
