"""All 12 SQLAlchemy persistence models for Phase 3 PostgreSQL source of truth.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from app.db.base import Base
from app.db.models.blockchain import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from app.db.models.evidence import (
    EvidenceConflictModel,
    EvidenceFileModel,
    IngestionRunModel,
    QuarantinedRecordModel,
    RecordProvenanceModel,
)
from app.db.models.correlation import (
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceCorrelationModel,
)
from app.db.models.feature import (
    BehavioralFeatureRecordModel,
    BehavioralFeatureRunModel,
)
from app.db.models.graph import GraphRunModel
from app.db.models.intelligence import (
    InvestigativeExplanationModel,
    InvestigativePriorityModel,
    InvestigativePriorityRunModel,
    InvestigativeSignalModel,
)
from app.db.models.ml import (
    MLAnomalyResultModel,
    MLExplanationModel,
    MLInferenceRunModel,
    MLModel,
    MLTrainingRunModel,
)
from app.db.models.network import NetworkObservationModel
from app.db.models.temporal import (
    TemporalAnalysisRunModel,
    TemporalFindingModel,
)
from app.db.models.unified import UnifiedObservationModel
from app.db.models.cases import (
    CaseActionModel,
    CaseActivityEventModel,
    CaseEntityReferenceModel,
    CaseEvidenceReferenceModel,
    CaseFindingReferenceModel,
    CaseNoteModel,
    InvestigationCaseModel,
)

__all__ = [
    "Base",
    # 12 Authoritative Phase 3 Tables:
    "EvidenceFileModel",           # 1. evidence_files
    "IngestionRunModel",            # 2. ingestion_runs
    "RecordProvenanceModel",        # 3. record_provenance
    "BlockchainTransactionModel",   # 4. blockchain_transactions
    "TransactionInputModel",        # 5. transaction_inputs
    "TransactionOutputModel",       # 6. transaction_outputs
    "NetworkObservationModel",      # 7. network_observations
    "BlockchainAddressModel",       # 8. blockchain_addresses
    "AddressTransactionModel",      # 9. address_transactions
    "UnifiedObservationModel",      # 10. unified_observations
    "QuarantinedRecordModel",       # 11. quarantined_records
    "EvidenceConflictModel",        # 12. evidence_conflicts
]

