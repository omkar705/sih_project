"""Phase 7 Behavioral Feature Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from app.feature.canonical import (
    compute_canonical_feature_result_hash,
    compute_deterministic_feature_key,
)
from app.feature.definitions import (
    ADDRESS_FEATURE_DEFINITIONS,
    FORBIDDEN_NAME_PATTERNS,
    IP_FEATURE_DEFINITIONS,
    TX_FEATURE_DEFINITIONS,
    FeatureRegistry,
    validate_feature_name_safety,
)
from app.feature.models import (
    BehavioralFeatureRecord,
    FeatureClass,
    FeatureDefinition,
    FeatureEntityType,
    FeatureValueType,
)
from app.feature.repository import FeatureRepository
from app.feature.schemas import (
    BehavioralFeatureRecordResponse,
    FeatureExtractionRequest,
    FeatureExtractionResponse,
)
from app.feature.service import BehavioralFeatureService
from app.feature.validation import (
    FeatureValidationError,
    validate_feature_record,
    validate_feature_records_batch,
)

__all__ = [
    "BehavioralFeatureRecord",
    "BehavioralFeatureRecordResponse",
    "BehavioralFeatureService",
    "FeatureClass",
    "FeatureDefinition",
    "FeatureEntityType",
    "FeatureExtractionRequest",
    "FeatureExtractionResponse",
    "FeatureRegistry",
    "FeatureRepository",
    "FeatureValidationError",
    "FeatureValueType",
    "IP_FEATURE_DEFINITIONS",
    "TX_FEATURE_DEFINITIONS",
    "ADDRESS_FEATURE_DEFINITIONS",
    "FORBIDDEN_NAME_PATTERNS",
    "compute_canonical_feature_result_hash",
    "compute_deterministic_feature_key",
    "validate_feature_name_safety",
    "validate_feature_record",
    "validate_feature_records_batch",
]
