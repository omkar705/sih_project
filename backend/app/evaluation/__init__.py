"""Phase 12 Scientific Evaluation Package.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

STRICT FIREWALL INVARIANT:
This package is strictly for post-hoc scientific evaluation and benchmarking.
Operational pipeline modules must NEVER import from this package.
"""

from app.evaluation.ablations import AblationStudyRunner
from app.evaluation.data_quality import DataQualityValidator
from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.metrics import ScientificMetricsCalculator
from app.evaluation.provenance_validator import ProvenanceValidator
from app.evaluation.runner import BenchmarkRunner
from app.evaluation.schemas import (
    AblationReport,
    AblationResultItem,
    CurveMetrics,
    DataQualityAuditReport,
    ProvenanceAuditReport,
    ProvenanceChainItem,
    RankingMetrics,
    ScenarioMetrics,
    ScientificBenchmarkReport,
    SeedStabilityReport,
    SensitivityReport,
    SensitivityResultItem,
)
from app.evaluation.sensitivity import SensitivityAnalyzer
from app.evaluation.stability import ModelStabilityEvaluator

__all__ = [
    "GroundTruthLoader",
    "ScientificMetricsCalculator",
    "AblationStudyRunner",
    "SensitivityAnalyzer",
    "ModelStabilityEvaluator",
    "DataQualityValidator",
    "ProvenanceValidator",
    "BenchmarkRunner",
    "RankingMetrics",
    "CurveMetrics",
    "ScenarioMetrics",
    "AblationResultItem",
    "AblationReport",
    "SensitivityResultItem",
    "SensitivityReport",
    "SeedStabilityReport",
    "DataQualityAuditReport",
    "ProvenanceChainItem",
    "ProvenanceAuditReport",
    "ScientificBenchmarkReport",
]
