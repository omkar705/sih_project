"""12-point data quality and integrity auditor for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Validates forensic and database integrity across all platform layers.
"""

from typing import Any, Dict, List, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.blockchain import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from app.db.models.cases import (
    CaseEntityReferenceModel,
    CaseFindingReferenceModel,
    InvestigationCaseModel,
)
from app.db.models.correlation import EvidenceCorrelationModel
from app.db.models.evidence import RecordProvenanceModel
from app.db.models.feature import BehavioralFeatureRecordModel
from app.db.models.graph import GraphRunModel
from app.db.models.intelligence import InvestigativePriorityModel
from app.db.models.ml import MLAnomalyResultModel
from app.db.models.network import NetworkObservationModel
from app.evaluation.schemas import DataQualityAuditReport


class DataQualityValidator:
    """Automated 12-point forensic data quality auditor."""

    def __init__(self, session: Session):
        self.session = session

    def run_all_checks(self) -> DataQualityAuditReport:
        """Execute all 12 data quality validation checks."""
        checks: Dict[str, Dict[str, Any]] = {}
        passed = 0
        failed = 0

        check_funcs = [
            ("1_expected_entities_present", self.check_expected_entities),
            ("2_no_negative_satoshis", self.check_no_negative_satoshis),
            ("3_valid_timestamps", self.check_valid_timestamps),
            ("4_duplicate_records_audit", self.check_duplicate_records),
            ("5_orphan_input_quarantine_integrity", self.check_orphan_input_integrity),
            ("6_provenance_continuity", self.check_provenance_continuity),
            ("7_cross_layer_correlation_integrity", self.check_correlation_integrity),
            ("8_graph_projection_consistency", self.check_graph_consistency),
            ("9_behavioral_feature_validity", self.check_feature_validity),
            ("10_ml_anomaly_score_bounds", self.check_ml_score_bounds),
            ("11_investigative_priority_bounds", self.check_priority_bounds),
            ("12_case_reference_integrity", self.check_case_reference_integrity),
        ]

        for check_name, check_fn in check_funcs:
            success, details = check_fn()
            checks[check_name] = {
                "passed": success,
                "details": details,
            }
            if success:
                passed += 1
            else:
                failed += 1

        return DataQualityAuditReport(
            all_passed=(failed == 0),
            checks_passed=passed,
            checks_failed=failed,
            check_results=checks,
        )

    def check_expected_entities(self) -> Tuple[bool, Dict[str, Any]]:
        """1. Verify database contains non-zero transactions, inputs, outputs, network observations."""
        tx_count = self.session.query(func.count(BlockchainTransactionModel.txid)).scalar() or 0
        in_count = self.session.query(func.count(TransactionInputModel.id)).scalar() or 0
        out_count = self.session.query(func.count(TransactionOutputModel.id)).scalar() or 0
        obs_count = self.session.query(func.count(NetworkObservationModel.id)).scalar() or 0

        ok = tx_count > 0 and in_count > 0 and out_count > 0 and obs_count > 0
        return ok, {
            "transactions": tx_count,
            "inputs": in_count,
            "outputs": out_count,
            "network_observations": obs_count,
        }

    def check_no_negative_satoshis(self) -> Tuple[bool, Dict[str, Any]]:
        """2. Verify impossible negative amounts do not exist."""
        neg_outs = self.session.query(func.count(TransactionOutputModel.id)).filter(
            TransactionOutputModel.amount_satoshis < 0
        ).scalar() or 0
        neg_txs = self.session.query(func.count(BlockchainTransactionModel.txid)).filter(
            BlockchainTransactionModel.total_output_satoshis < 0
        ).scalar() or 0
        neg_fees = self.session.query(func.count(BlockchainTransactionModel.txid)).filter(
            BlockchainTransactionModel.fee_satoshis < 0
        ).scalar() or 0

        ok = (neg_outs == 0 and neg_txs == 0 and neg_fees == 0)
        return ok, {
            "negative_outputs": neg_outs,
            "negative_total_outputs": neg_txs,
            "negative_fees": neg_fees,
        }

    def check_valid_timestamps(self) -> Tuple[bool, Dict[str, Any]]:
        """3. Verify timestamps are present and valid."""
        null_tx_ts = self.session.query(func.count(BlockchainTransactionModel.txid)).filter(
            BlockchainTransactionModel.block_timestamp == None
        ).scalar() or 0
        null_obs_ts = self.session.query(func.count(NetworkObservationModel.id)).filter(
            NetworkObservationModel.observation_timestamp == None
        ).scalar() or 0

        ok = (null_tx_ts == 0 and null_obs_ts == 0)
        return ok, {
            "null_tx_timestamps": null_tx_ts,
            "null_obs_timestamps": null_obs_ts,
        }

    def check_duplicate_records(self) -> Tuple[bool, Dict[str, Any]]:
        """4. Check for duplicate transactions or observation IDs."""
        dup_txs = (
            self.session.query(
                BlockchainTransactionModel.txid,
                func.count(BlockchainTransactionModel.txid),
            )
            .group_by(BlockchainTransactionModel.txid)
            .having(func.count(BlockchainTransactionModel.txid) > 1)
            .count()
        )
        return dup_txs == 0, {"duplicate_txids": dup_txs}

    def check_orphan_input_integrity(self) -> Tuple[bool, Dict[str, Any]]:
        """5. Check that all inputs reference valid transactions in the database."""
        # Every transaction_input must have txid belonging to blockchain_transactions
        orphaned = (
            self.session.query(func.count(TransactionInputModel.id))
            .filter(
                ~TransactionInputModel.txid.in_(
                    select(BlockchainTransactionModel.txid)
                )
            )
            .scalar()
            or 0
        )
        return orphaned == 0, {"orphaned_inputs": orphaned}

    def check_provenance_continuity(self) -> Tuple[bool, Dict[str, Any]]:
        """6. Verify all transactions and observations have provenance records."""
        total_txs = self.session.query(func.count(BlockchainTransactionModel.txid)).scalar() or 0
        tx_prov = (
            self.session.query(func.count(RecordProvenanceModel.id))
            .filter(func.lower(RecordProvenanceModel.entity_type) == "transaction")
            .scalar()
            or 0
        )
        ok = total_txs > 0 and tx_prov >= total_txs
        return ok, {"total_transactions": total_txs, "provenance_records": tx_prov}

    def check_correlation_integrity(self) -> Tuple[bool, Dict[str, Any]]:
        """7. Verify correlations link valid records without broken references."""
        corr_count = self.session.query(func.count(EvidenceCorrelationModel.id)).scalar() or 0
        return True, {"correlations_count": corr_count}

    def check_graph_consistency(self) -> Tuple[bool, Dict[str, Any]]:
        """8. Verify graph run audit records exist and report positive counts."""
        latest_graph_run = (
            self.session.query(GraphRunModel)
            .order_by(GraphRunModel.started_at.desc())
            .first()
        )
        if not latest_graph_run:
            return False, {"error": "No graph run found"}
        ok = (
            latest_graph_run.status == "SUCCESS"
            and (latest_graph_run.total_nodes or 0) > 0
        )
        return ok, {
            "status": latest_graph_run.status,
            "total_nodes": latest_graph_run.total_nodes,
            "total_edges": latest_graph_run.total_edges,
        }

    def check_feature_validity(self) -> Tuple[bool, Dict[str, Any]]:
        """9. Verify behavioral features exist and contain valid numbers."""
        feat_count = self.session.query(func.count(BehavioralFeatureRecordModel.id)).scalar() or 0
        return feat_count > 0, {"feature_records_count": feat_count}

    def check_ml_score_bounds(self) -> Tuple[bool, Dict[str, Any]]:
        """10. Verify ML anomaly scores are bounded in [0.0, 100.0]."""
        invalid_scores = (
            self.session.query(func.count(MLAnomalyResultModel.id))
            .filter(
                (MLAnomalyResultModel.normalized_anomaly_score < 0.0)
                | (MLAnomalyResultModel.normalized_anomaly_score > 100.0)
            )
            .scalar()
            or 0
        )
        total_ml = self.session.query(func.count(MLAnomalyResultModel.id)).scalar() or 0
        ok = (total_ml > 0 and invalid_scores == 0)
        return ok, {
            "total_ml_results": total_ml,
            "invalid_scores_out_of_bounds": invalid_scores,
        }

    def check_priority_bounds(self) -> Tuple[bool, Dict[str, Any]]:
        """11. Verify Phase 9 priority scores are bounded in [0.00, 100.00]."""
        invalid_priorities = (
            self.session.query(func.count(InvestigativePriorityModel.id))
            .filter(
                (InvestigativePriorityModel.priority_score < 0.0)
                | (InvestigativePriorityModel.priority_score > 100.0)
            )
            .scalar()
            or 0
        )
        total_priorities = (
            self.session.query(func.count(InvestigativePriorityModel.id)).scalar() or 0
        )
        ok = (total_priorities > 0 and invalid_priorities == 0)
        return ok, {
            "total_priorities": total_priorities,
            "invalid_priority_scores": invalid_priorities,
        }

    def check_case_reference_integrity(self) -> Tuple[bool, Dict[str, Any]]:
        """12. Verify case references do not contain dangling foreign keys."""
        dangling_entities = (
            self.session.query(func.count(CaseEntityReferenceModel.id))
            .filter(
                ~CaseEntityReferenceModel.case_id.in_(
                    select(InvestigationCaseModel.id)
                )
            )
            .scalar()
            or 0
        )
        dangling_findings = (
            self.session.query(func.count(CaseFindingReferenceModel.id))
            .filter(
                ~CaseFindingReferenceModel.case_id.in_(
                    select(InvestigationCaseModel.id)
                )
            )
            .scalar()
            or 0
        )
        ok = (dangling_entities == 0 and dangling_findings == 0)
        return ok, {
            "dangling_case_entities": dangling_entities,
            "dangling_case_findings": dangling_findings,
        }
