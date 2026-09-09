"""End-to-end ingestion pipeline orchestrator.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import time
from typing import Any, BinaryIO, Dict, List, Optional, TextIO, Union
import uuid

from app.ingestion.adapters.base import BaseAdapter
from app.ingestion.adapters.csv_adapter import CSVAdapter
from app.ingestion.adapters.json_adapter import JSONAdapter
from app.ingestion.adapters.xml_adapter import XMLAdapter
from app.ingestion.config import IngestionConfig, DEFAULT_INGESTION_CONFIG
from app.ingestion.detector import detect_format
from app.ingestion.exceptions import (
    IngestionError,
    MalformedInputSyntaxError,
    XMLSecurityViolationError,
    UnsupportedFormatError,
)
from app.ingestion.mappings.mapper import SchemaMapper
from app.ingestion.models.canonical import (
    CanonicalAddress,
    CanonicalNetworkObservation,
    CanonicalRecord,
    CanonicalTransaction,
    CanonicalTransactionInput,
    CanonicalTransactionOutput,
    CanonicalUnifiedObservation,
)
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.models.quarantine import ErrorCode, QuarantinedRecord, ValidationCategory
from app.ingestion.normalizers.bitcoin import (
    normalize_address,
    normalize_address_list,
    normalize_amount_list,
    normalize_script_type,
    normalize_txid,
)
from app.ingestion.normalizers.geo import normalize_asn, normalize_country_code
from app.ingestion.normalizers.ip import normalize_ip
from app.ingestion.normalizers.numeric import btc_to_satoshis, normalize_int, normalize_port, satoshis_to_btc
from app.ingestion.normalizers.timestamp import normalize_timestamp
from app.ingestion.provenance.tracker import ProvenanceTracker
from app.ingestion.quarantine.manager import QuarantineManager
from app.ingestion.validators.base import ValidationContext, ValidationDefect
from app.ingestion.validators.cross_record import CrossRecordValidator
from app.ingestion.validators.semantic import SemanticValidator
from app.ingestion.validators.structural import StructuralValidator
from app.ingestion.validators.syntactic import SyntacticValidator


@dataclass(frozen=True)
class IngestionResult:
    """Complete output produced by an ingestion execution run."""

    manifest: IngestionRunManifest
    valid_records: List[CanonicalRecord]
    quarantined_records: List[QuarantinedRecord]


class IngestionPipeline:
    """Orchestrates format detection, safe parsing, schema mapping, normalization,
    record-family-aware 4-tier validation, quarantine isolation, and provenance tracking.
    """

    def __init__(self, config: IngestionConfig = DEFAULT_INGESTION_CONFIG) -> None:
        self.config = config
        self.syntactic_validator = SyntacticValidator()
        self.structural_validator = StructuralValidator()
        self.semantic_validator = SemanticValidator()
        self.cross_record_validator = CrossRecordValidator()

    def _get_adapter(self, fmt: str) -> BaseAdapter:
        """Select appropriate format adapter."""
        if fmt in ("csv", "tsv"):
            return CSVAdapter(self.config)
        elif fmt in ("json", "ndjson", "jsonl"):
            return JSONAdapter(self.config)
        elif fmt == "xml":
            return XMLAdapter(self.config)
        raise UnsupportedFormatError(f"Unsupported input format '{fmt}'")

    def ingest_file(
        self, file_path: Union[Path, str], schema_override: Optional[str] = None
    ) -> IngestionResult:
        """Execute complete offline ingestion pipeline on a filesystem evidence file."""
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"Source evidence file not found: {path}")

        file_sha256 = ProvenanceTracker.compute_file_sha256(path)
        file_size = path.stat().st_size
        file_name = path.name

        fmt = detect_format(path)
        adapter = self._get_adapter(fmt)

        run_id = str(uuid.uuid4())
        started_at = datetime.now(timezone.utc)
        start_mono = time.monotonic()

        quarantine_mgr = QuarantineManager()
        self.cross_record_validator.reset()

        valid_records: List[CanonicalRecord] = []
        detected_schema_family = schema_override or "unknown"
        duplicate_count = 0
        total_observed = 0

        try:
            for raw_record in adapter.parse_file(path):
                total_observed += 1
                rec_idx = raw_record.record_index  # 1-based index
                raw_dict = raw_record.raw_data
                raw_snippet = raw_record.raw_snippet

                # 1. Map raw fields to canonical aliases & detect record family
                mapped, family, _ = SchemaMapper.map_record(raw_dict, schema_override=schema_override)
                if detected_schema_family == "unknown":
                    detected_schema_family = family

                # Build validation context
                ctx = ValidationContext(
                    record_family=family,
                    record_index=rec_idx,
                    source_file_name=file_name,
                    source_file_sha256=file_sha256,
                    raw_snippet=raw_snippet,
                    raw_data=raw_dict,
                )

                # Record-level provenance
                rec_prov = ProvenanceTracker.create_record_provenance(
                    source_file_sha256=file_sha256,
                    source_file_name=file_name,
                    source_record_index=rec_idx,
                    raw_snippet=raw_snippet,
                )

                # 2. Tier 1: Syntactic Validation
                syn_res = self.syntactic_validator.validate(mapped, ctx)
                if not syn_res.is_valid:
                    for defect in syn_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=file_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                # 3. Tier 2: Structural Validation
                struct_res = self.structural_validator.validate(mapped, ctx)
                if not struct_res.is_valid:
                    for defect in struct_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=file_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                # 4. Tier 3: Semantic Validation (Family-Aware)
                sem_res = self.semantic_validator.validate(mapped, ctx)
                if not sem_res.is_valid:
                    for defect in sem_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=file_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                # 5. Tier 4: Cross-Record Batch Duplicate Validation
                cross_res = self.cross_record_validator.validate(mapped, ctx)
                if not cross_res.is_valid:
                    duplicate_count += 1
                    for defect in cross_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=file_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                # 6. Normalization & Canonical Model Instantiation
                try:
                    canonical_obj = self._build_canonical_record(mapped, family, rec_prov, rec_idx)
                    valid_records.append(canonical_obj)
                except Exception as norm_err:
                    quarantine_mgr.record_defect(
                        defect=ValidationDefect(
                            category=ValidationCategory.STRUCTURAL,
                            error_code=ErrorCode.ERR_INVALID_DATA_TYPE,
                            message=f"Normalization failed: {norm_err}",
                            field_name=None,
                        ),
                        source_file_sha256=file_sha256,
                        source_file_name=file_name,
                        source_record_index=rec_idx,
                        source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                        raw_snippet=raw_snippet,
                    )

        except (XMLSecurityViolationError, MalformedInputSyntaxError) as fatal_err:
            code = (
                ErrorCode.ERR_XML_SECURITY_VIOLATION
                if isinstance(fatal_err, XMLSecurityViolationError)
                else (
                    ErrorCode.ERR_MALFORMED_XML_SYNTAX
                    if fmt == "xml"
                    else (
                        ErrorCode.ERR_MALFORMED_JSON_SYNTAX
                        if fmt in ("json", "ndjson")
                        else ErrorCode.ERR_MALFORMED_CSV_SYNTAX
                    )
                )
            )
            quarantine_mgr.record_defect(
                defect=ValidationDefect(
                    category=ValidationCategory.MALFORMED_INPUT,
                    error_code=code,
                    message=str(fatal_err),
                    is_fatal=True,
                ),
                source_file_sha256=file_sha256,
                source_file_name=file_name,
                source_record_index=None,
                source_record_identifier=None,
                raw_snippet=str(fatal_err)[: self.config.quarantine_snippet_max_length],
            )

        duration_ms = round((time.monotonic() - start_mono) * 1000.0, 2)
        completed_at = datetime.now(timezone.utc)

        # Compute deterministic canonical dataset hash
        dataset_hash = ProvenanceTracker.compute_canonical_dataset_hash(valid_records)

        # Determine run status
        if quarantine_mgr.total_quarantined == 0 and len(valid_records) > 0:
            status = "SUCCESS"
        elif len(valid_records) > 0 and quarantine_mgr.total_quarantined > 0:
            status = "PARTIAL_SUCCESS"
        else:
            status = "FAILED"

        manifest = IngestionRunManifest(
            run_id=run_id,
            source_file_path=str(path),
            source_file_sha256=file_sha256,
            source_file_size_bytes=file_size,
            source_format=fmt,
            detected_schema=detected_schema_family,
            schema_version="1.0.0",
            parser_version="1.0.0",
            started_at=started_at.isoformat(),
            completed_at=completed_at.isoformat(),
            duration_ms=duration_ms,
            total_records=total_observed,
            valid_records=len(valid_records),
            quarantined_records=quarantine_mgr.total_quarantined,
            duplicate_records=duplicate_count,
            status=status,
            canonical_dataset_hash=dataset_hash,
            validation_summary=quarantine_mgr.error_summary,
        )

        return IngestionResult(
            manifest=manifest,
            valid_records=valid_records,
            quarantined_records=quarantine_mgr.records,
        )

    def ingest_stream(
        self,
        stream: Union[BinaryIO, TextIO],
        format_hint: str,
        source_name: str = "memory_stream",
        schema_override: Optional[str] = None,
    ) -> IngestionResult:
        """Execute offline ingestion pipeline directly on an in-memory or network-less stream."""
        # Calculate SHA-256 of stream contents
        pos = stream.tell()
        content = stream.read()
        stream.seek(pos)

        raw_bytes = content.encode("utf-8") if isinstance(content, str) else content
        file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        file_size = len(raw_bytes)

        adapter = self._get_adapter(format_hint)
        run_id = str(uuid.uuid4())
        started_at = datetime.now(timezone.utc)
        start_mono = time.monotonic()

        quarantine_mgr = QuarantineManager()
        self.cross_record_validator.reset()

        valid_records: List[CanonicalRecord] = []
        detected_schema_family = schema_override or "unknown"
        duplicate_count = 0
        total_observed = 0

        try:
            for raw_record in adapter.parse_stream(stream):
                total_observed += 1
                rec_idx = raw_record.record_index
                raw_dict = raw_record.raw_data
                raw_snippet = raw_record.raw_snippet

                mapped, family, _ = SchemaMapper.map_record(raw_dict, schema_override=schema_override)
                if detected_schema_family == "unknown":
                    detected_schema_family = family

                ctx = ValidationContext(
                    record_family=family,
                    record_index=rec_idx,
                    source_file_name=source_name,
                    source_file_sha256=file_sha256,
                    raw_snippet=raw_snippet,
                    raw_data=raw_dict,
                )

                rec_prov = ProvenanceTracker.create_record_provenance(
                    source_file_sha256=file_sha256,
                    source_file_name=source_name,
                    source_record_index=rec_idx,
                    raw_snippet=raw_snippet,
                )

                syn_res = self.syntactic_validator.validate(mapped, ctx)
                if not syn_res.is_valid:
                    for defect in syn_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=source_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                struct_res = self.structural_validator.validate(mapped, ctx)
                if not struct_res.is_valid:
                    for defect in struct_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=source_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                sem_res = self.semantic_validator.validate(mapped, ctx)
                if not sem_res.is_valid:
                    for defect in sem_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=source_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                cross_res = self.cross_record_validator.validate(mapped, ctx)
                if not cross_res.is_valid:
                    duplicate_count += 1
                    for defect in cross_res.defects:
                        quarantine_mgr.record_defect(
                            defect=defect,
                            source_file_sha256=file_sha256,
                            source_file_name=source_name,
                            source_record_index=rec_idx,
                            source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                            raw_snippet=raw_snippet,
                        )
                    continue

                try:
                    canonical_obj = self._build_canonical_record(mapped, family, rec_prov, rec_idx)
                    valid_records.append(canonical_obj)
                except Exception as norm_err:
                    quarantine_mgr.record_defect(
                        defect=ValidationDefect(
                            category=ValidationCategory.STRUCTURAL,
                            error_code=ErrorCode.ERR_INVALID_DATA_TYPE,
                            message=f"Normalization failed: {norm_err}",
                            field_name=None,
                        ),
                        source_file_sha256=file_sha256,
                        source_file_name=source_name,
                        source_record_index=rec_idx,
                        source_record_identifier=mapped.get("txid") or mapped.get("observation_id"),
                        raw_snippet=raw_snippet,
                    )

        except (XMLSecurityViolationError, MalformedInputSyntaxError) as fatal_err:
            code = (
                ErrorCode.ERR_XML_SECURITY_VIOLATION
                if isinstance(fatal_err, XMLSecurityViolationError)
                else (
                    ErrorCode.ERR_MALFORMED_XML_SYNTAX
                    if format_hint == "xml"
                    else (
                        ErrorCode.ERR_MALFORMED_JSON_SYNTAX
                        if format_hint in ("json", "ndjson")
                        else ErrorCode.ERR_MALFORMED_CSV_SYNTAX
                    )
                )
            )
            quarantine_mgr.record_defect(
                defect=ValidationDefect(
                    category=ValidationCategory.MALFORMED_INPUT,
                    error_code=code,
                    message=str(fatal_err),
                    is_fatal=True,
                ),
                source_file_sha256=file_sha256,
                source_file_name=source_name,
                source_record_index=None,
                source_record_identifier=None,
                raw_snippet=str(fatal_err)[: self.config.quarantine_snippet_max_length],
            )

        duration_ms = round((time.monotonic() - start_mono) * 1000.0, 2)
        completed_at = datetime.now(timezone.utc)
        dataset_hash = ProvenanceTracker.compute_canonical_dataset_hash(valid_records)

        if quarantine_mgr.total_quarantined == 0 and len(valid_records) > 0:
            status = "SUCCESS"
        elif len(valid_records) > 0 and quarantine_mgr.total_quarantined > 0:
            status = "PARTIAL_SUCCESS"
        else:
            status = "FAILED"

        manifest = IngestionRunManifest(
            run_id=run_id,
            source_file_path=source_name,
            source_file_sha256=file_sha256,
            source_file_size_bytes=file_size,
            source_format=format_hint,
            detected_schema=detected_schema_family,
            schema_version="1.0.0",
            parser_version="1.0.0",
            started_at=started_at.isoformat(),
            completed_at=completed_at.isoformat(),
            duration_ms=duration_ms,
            total_records=total_observed,
            valid_records=len(valid_records),
            quarantined_records=quarantine_mgr.total_quarantined,
            duplicate_records=duplicate_count,
            status=status,
            canonical_dataset_hash=dataset_hash,
            validation_summary=quarantine_mgr.error_summary,
        )

        return IngestionResult(
            manifest=manifest,
            valid_records=valid_records,
            quarantined_records=quarantine_mgr.records,
        )

    def _build_canonical_record(
        self, mapped: Dict[str, Any], family: str, prov: RecordProvenance, index: int
    ) -> CanonicalRecord:
        """Construct strongly typed canonical record from validated dictionary."""
        if family == "unified_observation":
            tot_sat = btc_to_satoshis(mapped.get("total_amount", 0.0))
            fee_sat = btc_to_satoshis(mapped.get("fee", 0.0))
            amt_btc, amt_sat = normalize_amount_list(mapped.get("amounts"))

            return CanonicalUnifiedObservation(
                observation_id=str(mapped.get("observation_id") or f"obs_{index}"),
                timestamp=normalize_timestamp(mapped["timestamp"])[1],
                src_ip=normalize_ip(mapped["src_ip"]),
                dst_ip=normalize_ip(mapped["dst_ip"]),
                src_port=normalize_port(mapped["src_port"]),
                dst_port=normalize_port(mapped["dst_port"]),
                txid=normalize_txid(mapped.get("txid")),
                input_addresses=normalize_address_list(mapped.get("input_addresses")),
                output_addresses=normalize_address_list(mapped.get("output_addresses")),
                amounts=amt_btc,
                amounts_satoshis=amt_sat,
                total_amount=satoshis_to_btc(tot_sat),
                total_amount_satoshis=tot_sat,
                fee=satoshis_to_btc(fee_sat),
                fee_satoshis=fee_sat,
                script_type=normalize_script_type(mapped.get("script_type")),
                geo_country=normalize_country_code(mapped["geo_country"]),
                asn=normalize_asn(mapped["asn"]),
                observation_type=str(mapped.get("observation_type") or "blockchain_linked_relay"),
                provenance=prov,
            )

        elif family == "transaction":
            fee_sat = btc_to_satoshis(mapped["fee"])
            in_sat = btc_to_satoshis(mapped["total_input"])
            out_sat = btc_to_satoshis(mapped["total_output"])

            return CanonicalTransaction(
                txid=normalize_txid(mapped["txid"]) or mapped["txid"],
                timestamp=normalize_timestamp(mapped["timestamp"])[1],
                fee=satoshis_to_btc(fee_sat),
                fee_satoshis=fee_sat,
                total_input=satoshis_to_btc(in_sat),
                total_input_satoshis=in_sat,
                total_output=satoshis_to_btc(out_sat),
                total_output_satoshis=out_sat,
                input_count=normalize_int(mapped.get("input_count", 1), "input_count"),
                output_count=normalize_int(mapped.get("output_count", 1), "output_count"),
                script_type=normalize_script_type(mapped.get("script_type")),
                provenance=prov,
            )

        elif family == "network_observation":
            return CanonicalNetworkObservation(
                observation_id=str(mapped.get("observation_id") or f"obs_{index}"),
                timestamp=normalize_timestamp(mapped["timestamp"])[1],
                src_ip=normalize_ip(mapped["src_ip"]),
                dst_ip=normalize_ip(mapped["dst_ip"]),
                src_port=normalize_port(mapped["src_port"]),
                dst_port=normalize_port(mapped["dst_port"]),
                txid=normalize_txid(mapped.get("txid")),
                geo_country=normalize_country_code(mapped["geo_country"]),
                asn=normalize_asn(mapped["asn"]),
                packet_size_bytes=normalize_int(mapped.get("packet_size_bytes", 300), "packet_size_bytes"),
                relay_protocol=str(mapped.get("relay_protocol", "bitcoin-p2p")),
                provenance=prov,
            )

        elif family == "transaction_input":
            sat = btc_to_satoshis(mapped["amount"])
            prev_idx = mapped.get("prev_output_index")
            return CanonicalTransactionInput(
                txid=normalize_txid(mapped["txid"]) or mapped["txid"],
                input_index=normalize_int(mapped["input_index"], "input_index"),
                address=normalize_address(mapped["address"]),
                amount=satoshis_to_btc(sat),
                amount_satoshis=sat,
                prev_txid=normalize_txid(mapped.get("prev_txid")),
                prev_output_index=normalize_int(prev_idx, "prev_output_index") if prev_idx is not None and str(prev_idx).strip() != "" else None,
                provenance=prov,
            )

        elif family == "transaction_output":
            sat = btc_to_satoshis(mapped["amount"])
            return CanonicalTransactionOutput(
                txid=normalize_txid(mapped["txid"]) or mapped["txid"],
                output_index=normalize_int(mapped["output_index"], "output_index"),
                address=normalize_address(mapped["address"]),
                amount=satoshis_to_btc(sat),
                amount_satoshis=sat,
                script_type=normalize_script_type(mapped.get("script_type")),
                provenance=prov,
            )

        elif family == "address":
            return CanonicalAddress(
                address=normalize_address(mapped["address"]),
                address_type=str(mapped.get("address_type") or "segwit_v0"),
                first_seen=normalize_timestamp(mapped["first_seen"])[1],
                last_seen=normalize_timestamp(mapped["last_seen"])[1],
                tx_count=normalize_int(mapped["tx_count"], "tx_count"),
                provenance=prov,
            )

        raise IngestionError(f"Unsupported canonical record family: '{family}'")
